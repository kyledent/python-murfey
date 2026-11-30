import json
from pathlib import Path
from typing import Optional
from unittest.mock import ANY, MagicMock, patch
from urllib.parse import urlparse

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from murfey.instrument_server.api import (
    _get_murfey_url,
    router as client_router,
    validate_session_token,
)
from murfey.util import posix_path
from murfey.util.api import url_path_for
from murfey.util.config import MachineConfig


def set_up_test_client(session_id: Optional[int] = None):
    """
    Helper function to set up a test client for the instrument server with validation
    checks disabled.
    """
    # Set up the instrument server
    client_app = FastAPI()
    if session_id:
        client_app.dependency_overrides[validate_session_token] = lambda: session_id
    client_app.include_router(client_router)
    return TestClient(client_app)


@pytest.mark.parametrize(
    "test_params",
    (
        # Server URL to use
        ("default",),
        ("0.0.0.0:8000",),
        ("murfey_server",),
        ("http://murfey_server:8000",),
        ("http://murfey_server:8080/api",),
    ),
)
def test_get_murfey_url(
    test_params: tuple[str],
    mock_client_configuration,  # From conftest.py
):
    # Unpack test_params
    (server_url_to_test,) = test_params

    # Replace the server URL from the fixture with other ones for testing
    if server_url_to_test != "default":
        mock_client_configuration["Murfey"]["server"] = server_url_to_test

    # Mock the module-wide config variable with the fixture value
    # The fixture is only loaded within the test function, so this patch
    # has to happen inside the function instead of as a decorator
    with patch("murfey.instrument_server.api.config", mock_client_configuration):
        known_server = _get_murfey_url()

    # Prepend 'http://' to config URLs that don't have it for the comparison
    # Otherwise, urlparse stores it under the 'path' attribute
    original_url = str(mock_client_configuration["Murfey"].get("server"))
    if not original_url.startswith(("http://", "https://")):
        original_url = f"http://{original_url}"

    # Check that the components of the result match those in the config
    parsed_original = urlparse(original_url)
    parsed_server = urlparse(known_server)
    assert parsed_server.scheme in ("http", "https")
    assert parsed_server.hostname == parsed_original.hostname
    assert parsed_server.port == parsed_original.port
    assert parsed_server.netloc == parsed_original.netloc
    assert parsed_server.path == parsed_original.path


def test_check_multigrid_controller_status(mocker: MockerFixture):
    session_id = 1

    # Patch out the multigrid controllers that have been stored in memory
    mock_controller = MagicMock()
    mock_controller.dormant = False
    mock_controller.finalising = False
    mocker.patch(
        "murfey.instrument_server.api.controllers", {session_id: mock_controller}
    )

    # Set up the test client
    client_server = set_up_test_client(session_id=session_id)
    url_path = url_path_for(
        "api.router", "check_multigrid_controller_status", session_id=session_id
    )
    response = client_server.get(url_path)

    # Check that the result is as expected
    assert response.status_code == 200
    assert response.json() == {
        "dormant": False,
        "exists": True,
        "finalising": False,
    }


@pytest.mark.parametrize(
    "has_gain_reference_directory",
    (True, False),
)
def test_get_possible_otf_dirs(
    mocker: MockerFixture,
    has_gain_reference_directory: bool,
    tmp_path: Path,
):
    session_id = 1

    # Set up client-side OTF files
    otf_dir = tmp_path / "otfs" / "otfs-123456"
    otf_dir.mkdir(parents=True, exist_ok=True)
    for stem in ("far_red.tiff", "red.tiff", "green.tiff", "blue.tiff"):
        file = otf_dir / stem
        file.touch(exist_ok=True)

    # Mock the stored tokens
    mocker.patch("murfey.instrument_server.api.tokens", {session_id: "dummy"})

    # Mock the stored Murfey URL
    mocker.patch(
        "murfey.instrument_server.api.murfey_server_url",
        MagicMock(url="dummy"),
    )

    # Mock the GET request
    mock_machine_config = json.loads(
        MachineConfig(
            gain_reference_directory=otf_dir.parent
            if has_gain_reference_directory
            else None
        ).model_dump_json()
    )
    mock_response = MagicMock()
    mock_response.json.return_value = mock_machine_config
    mocker.patch(
        "murfey.instrument_server.api.requests.get", return_value=mock_response
    )

    # Set up the test client
    client_server = set_up_test_client(session_id=session_id)
    url_path = url_path_for(
        "api.router",
        "get_possible_otf_dirs",
        instrument_name="sim",
        session_id=session_id,
    )
    response = client_server.get(url_path)

    # Check that the result is as expected
    assert response.json() == (
        [
            {
                "name": str(otf_dir.name),
                "description": "",
                "size": ANY,
                "timestamp": ANY,
                "full_path": str(otf_dir),
            }
        ]
        if has_gain_reference_directory
        else []
    )


@pytest.mark.parametrize(
    "test_params",
    (
        # Rsync URL settings
        ("http://1.1.1.1",),  # When rsync_url is provided
        ("",),  # When rsync_url is blank
        (None,),  # When rsync_url not provided
    ),
)
def test_upload_otf_dir(
    mocker: MockerFixture,
    test_params: tuple[Optional[str]],
    tmp_path: Path,
):
    # Unpack test parameters and define other ones
    (rsync_url_setting,) = test_params
    server_url = "https://murfey.server.test"
    instrument_name = "murfey"
    session_id = 1

    # Mock out objects
    mock_request = mocker.patch("murfey.instrument_server.api.requests")
    mock_get_server_url = mocker.patch("murfey.instrument_server.api._get_murfey_url")
    mock_subprocess = mocker.patch("murfey.instrument_server.api.subprocess")
    mocker.patch("murfey.instrument_server.api.tokens", {session_id: ANY})

    # Create a mock machine config base on the test params
    rsync_module = "data"
    rsync_basepath = tmp_path / "data"
    otf_dir = "C:/ProgramData/SIM/OTFs"
    mock_machine_config = {
        "rsync_module": rsync_module,
        "rsync_basepath": str(rsync_basepath),
        "gain_reference_directory": otf_dir,
    }
    if rsync_url_setting is not None:
        mock_machine_config["rsync_url"] = rsync_url_setting

    # Assign expected values to the mock objects
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = mock_machine_config
    mock_request.get.return_value = mock_response
    mock_get_server_url.return_value = server_url
    mock_subprocess.run.return_value = MagicMock(returncode=0)

    # Construct payload and pass request to function
    otf_folder_name = "OTFs-123456"
    otf_dir_path = f"{otf_dir}/{otf_folder_name}"
    visit_path = "2025/aa00000-0"
    destination_dir = "setup"
    payload = {
        "dir_path": otf_dir_path,
        "visit_path": visit_path,
        "destination_dir": destination_dir,
    }

    # Set up instrument server test client
    client_server = set_up_test_client(session_id=session_id)

    # Poke the endpoint with the expected data
    url_path = url_path_for(
        "api.router",
        "upload_otf_dir",
        instrument_name=instrument_name,
        session_id=session_id,
    )
    response = client_server.post(url_path, json=payload)

    # Check that the machine config request was called
    machine_config_url = url_path_for(
        "session_control.router",
        "machine_info_by_instrument",
        instrument_name=instrument_name,
    )
    mock_request.get.assert_called_once_with(
        f"{server_url}{machine_config_url}",
        headers={"Authorization": ANY},
    )

    # Check that the subprocess was run with the expected arguments
    # If no rsync_url key is provided, or rsync_url key is empty,
    # It should default to the server URL
    expected_rsync_url = (
        urlparse(server_url) if not rsync_url_setting else urlparse(rsync_url_setting)
    )
    expected_rsync_path = (
        f"{expected_rsync_url.hostname}::{rsync_module}/{visit_path}/{destination_dir}"
    )
    expected_rsync_cmd = [
        "rsync",
        "-a",
        posix_path(Path(otf_dir_path)),
        expected_rsync_path,
    ]
    expected_destination_path = (
        rsync_basepath / visit_path / destination_dir / otf_folder_name
    )

    mock_subprocess.run.assert_called_once_with(
        expected_rsync_cmd,
        capture_output=True,
        text=True,
    )

    # Check that the function ran through to completion successfully
    assert response.json() == {
        "success": True,
        "destination_path": str(expected_destination_path),
    }


@pytest.mark.parametrize(
    "test_params",
    (
        # Rsync URL settings
        ("http://1.1.1.1",),  # When rsync_url is provided
        ("",),  # When rsync_url is blank
        (None,),  # When rsync_url not provided
    ),
)
def test_upload_gain_reference(
    mocker: MockerFixture,
    test_params: tuple[Optional[str]],
):
    # Unpack test parameters and define other ones
    (rsync_url_setting,) = test_params
    server_url = "https://murfey.server.test"
    instrument_name = "murfey"
    session_id = 1

    # Mock out objects
    mock_request = mocker.patch("murfey.instrument_server.api.requests")
    mock_get_server_url = mocker.patch("murfey.instrument_server.api._get_murfey_url")
    mock_subprocess = mocker.patch("murfey.instrument_server.api.subprocess")
    mocker.patch("murfey.instrument_server.api.tokens", {session_id: ANY})

    # Create a mock machine config base on the test params
    rsync_module = "data"
    gain_ref_dir = "C:/ProgramData/Gatan/Gain Reference"
    mock_machine_config = {
        "rsync_module": rsync_module,
        "gain_reference_directory": gain_ref_dir,
    }
    if rsync_url_setting is not None:
        mock_machine_config["rsync_url"] = rsync_url_setting

    # Assign expected values to the mock objects
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = mock_machine_config
    mock_request.get.return_value = mock_response
    mock_get_server_url.return_value = server_url
    mock_subprocess.run.return_value = MagicMock(returncode=0)

    # Construct payload and pass request to function
    gain_ref_file = f"{gain_ref_dir}/gain.mrc"
    visit_path = "2025/aa00000-0"
    gain_dest_dir = "processing"
    payload = {
        "gain_path": gain_ref_file,
        "visit_path": visit_path,
        "gain_destination_dir": gain_dest_dir,
    }

    # Set up instrument server test client
    client_server = set_up_test_client(session_id=session_id)

    # Poke the endpoint with the expected data
    url_path = url_path_for(
        "api.router",
        "upload_gain_reference",
        instrument_name=instrument_name,
        session_id=session_id,
    )
    response = client_server.post(url_path, json=payload)

    # Check that the machine config request was called
    machine_config_url = f"{server_url}{url_path_for('session_control.router', 'machine_info_by_instrument', instrument_name=instrument_name)}"
    mock_request.get.assert_called_once_with(
        machine_config_url,
        headers={"Authorization": ANY},
    )

    # Check that the subprocess was run with the expected arguments
    # If no rsync_url key is provided, or rsync_url key is empty,
    # It should default to the server URL
    expected_rsync_url = (
        urlparse(server_url) if not rsync_url_setting else urlparse(rsync_url_setting)
    )
    expected_rsync_path = f"{expected_rsync_url.hostname}::{rsync_module}/{visit_path}/{gain_dest_dir}/gain.mrc"
    expected_rsync_cmd = [
        "rsync",
        posix_path(Path(gain_ref_file)),
        expected_rsync_path,
    ]
    mock_subprocess.run.assert_called_once_with(
        expected_rsync_cmd,
        capture_output=True,
        text=True,
    )

    # Check that the function ran through to completion successfully
    assert response.json() == {"success": True}


def _example_cassette_layout(visit_name: str) -> dict:
    return {
        "visit_name": visit_name,
        "instrument_name": "murfey",
        "generated_at": "2026-11-30T12:00:00",
        "slots": [
            {
                "slot": 1,
                "sample_id": 11,
                "sample_name": "ribosome",
                "position_in_grid_box": "1",
                "grid_box_id": 21,
            },
            {
                "slot": 3,
                "sample_id": 12,
                "sample_name": "apoferritin",
                "support": "Quantifoil gold, Holey carbon, 300 mesh, R 1.2/1.3",
                "position_in_grid_box": "2",
                "grid_box_id": 22,
                "grid_box_code": "GB-07",
                "puck_id": 31,
                "puck_code": "PUCK-01",
                "comments": "thin ice",
            },
        ],
        "shared_slots": [],
    }


def _post_cassette_layout(download_dir: Path, layout: dict, session_id: int = 1):
    client_server = set_up_test_client(session_id=session_id)
    url_path = url_path_for(
        "api.router",
        "write_cassette_layout",
        visit_name=layout["visit_name"],
        session_id=session_id,
    )
    return client_server.post(
        url_path, json={"download_dir": str(download_dir), "layout": layout}
    )


def test_write_cassette_layout(tmp_path: Path):
    visit_name = "cm12345-6"
    download_dir = tmp_path / "cassette_layouts" / visit_name

    response = _post_cassette_layout(download_dir, _example_cassette_layout(visit_name))

    json_file = download_dir / "cassette_layout_20261130_120000.json"
    csv_file = download_dir / "cassette_layout_20261130_120000.csv"
    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "changed": True,
        "files": [str(json_file), str(csv_file)],
        "slots": 2,
        "shared_slots": [],
        "changes": None,
    }

    written = json.loads(json_file.read_text())
    assert written["visit_name"] == visit_name
    assert written["file"] == json_file.name
    assert written["previous"] is None
    assert [s["slot"] for s in written["slots"]] == [1, 3]

    # The undated files hold the same, most recent layout
    assert (download_dir / "cassette_layout.json").read_text() == json_file.read_text()
    rows = (download_dir / "cassette_layout.csv").read_text().splitlines()
    assert rows == csv_file.read_text().splitlines()
    assert rows[0].startswith(
        "slot,sample_name,support,position_in_grid_box,grid_box_code"
    )
    assert rows[1].startswith("1,ribosome,,1,,")
    assert rows[2].startswith(
        '3,apoferritin,"Quantifoil gold, Holey carbon, 300 mesh, R 1.2/1.3",2,GB-07'
    )
    assert not list(download_dir.glob(".*.tmp"))


def test_write_cassette_layout_unchanged(tmp_path: Path):
    visit_name = "cm12345-6"
    download_dir = tmp_path / visit_name
    first = _example_cassette_layout(visit_name)
    _post_cassette_layout(download_dir, first)

    again = {**first, "generated_at": "2026-11-30T12:30:00"}
    response = _post_cassette_layout(download_dir, again)

    assert response.json()["changed"] is False
    assert response.json()["files"] == []
    assert sorted(f.name for f in download_dir.glob("cassette_layout_*")) == [
        "cassette_layout_20261130_120000.csv",
        "cassette_layout_20261130_120000.json",
    ]


def test_write_cassette_layout_records_changes(tmp_path: Path):
    visit_name = "cm12345-6"
    download_dir = tmp_path / visit_name
    first = _example_cassette_layout(visit_name)
    first["slots"].append({"slot": 5, "sample_id": 14, "sample_name": "spare"})
    _post_cassette_layout(download_dir, first)

    # Ribosome moves to slot 2, apoferritin gains a comment, a new grid takes slot 4,
    # and the spare grid is gone
    second = _example_cassette_layout(visit_name)
    second["generated_at"] = "2026-11-30T14:05:09"
    second["slots"][0]["slot"] = 2
    second["slots"][1]["comments"] = "re-clipped"
    second["slots"].append({"slot": 4, "sample_id": 13, "sample_name": "aldolase"})
    response = _post_cassette_layout(download_dir, second)

    assert response.json()["changed"] is True
    changes = response.json()["changes"]
    assert [s["sample_id"] for s in changes["added"]] == [13]
    assert [s["sample_id"] for s in changes["removed"]] == [14]
    assert changes["moved"] == [
        {"sample_id": 11, "sample_name": "ribosome", "previous_slot": 1, "slot": 2}
    ]
    assert [(s["sample_id"], s["comments"]) for s in changes["updated"]] == [
        (12, "re-clipped")
    ]

    written = json.loads(
        (download_dir / "cassette_layout_20261130_140509.json").read_text()
    )
    assert written["previous"] == "cassette_layout_20261130_120000.json"
    assert written["changes"] == changes
    latest = json.loads((download_dir / "cassette_layout.json").read_text())
    assert latest["file"] == "cassette_layout_20261130_140509.json"
    # The first layout is kept as it was
    assert (
        json.loads((download_dir / "cassette_layout_20261130_120000.json").read_text())[
            "slots"
        ][0]["slot"]
        == 1
    )


def test_write_cassette_layout_same_second(tmp_path: Path):
    visit_name = "cm12345-6"
    download_dir = tmp_path / visit_name
    first = _example_cassette_layout(visit_name)
    _post_cassette_layout(download_dir, first)

    second = _example_cassette_layout(visit_name)
    second["slots"][0]["comments"] = "changed within the same second"
    response = _post_cassette_layout(download_dir, second)

    assert response.json()["files"][0].endswith(
        "cassette_layout_20261130_120000_2.json"
    )
    written = json.loads(
        (download_dir / "cassette_layout_20261130_120000_2.json").read_text()
    )
    assert written["previous"] == "cassette_layout_20261130_120000.json"


def test_write_cassette_layout_rejects_bad_visit_name(tmp_path: Path):
    session_id = 1
    client_server = set_up_test_client(session_id=session_id)
    url_path = url_path_for(
        "api.router",
        "write_cassette_layout",
        visit_name="cm12345-6;rm",
        session_id=session_id,
    )
    response = client_server.post(
        url_path,
        json={
            "download_dir": str(tmp_path / "out"),
            "layout": _example_cassette_layout("cm12345-6"),
        },
    )
    assert response.json()["success"] is False
    assert not (tmp_path / "out").exists()
