"""
Exports the cassette layout for the seeded visit and shows what the instrument server
wrote, going through the same HTTP calls the Murfey web UI makes:

1. log in;
2. create a Murfey session for the visit;
3. link the instrument server to that session;
4. ask the Murfey server to export the cassette layout.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import requests

from murfey.util.api import url_path_for

SERVER = os.environ.get("MURFEY_SERVER_URL", "http://murfey-server:8000").rstrip("/")
INSTRUMENT = os.environ.get("DEMO_INSTRUMENT", "m12")
VISIT = os.environ.get("DEMO_VISIT", "cm40001-1")
LAYOUT_DIR = Path(os.environ.get("CASSETTE_LAYOUT_DIR", "/cassette-layouts"))


def _log_in(attempts: int = 30) -> dict[str, str]:
    for _ in range(attempts):
        try:
            response = requests.post(
                f"{SERVER}{url_path_for('auth.router', 'generate_token')}",
                data={
                    "username": os.environ["MURFEY_DEMO_USER"],
                    "password": os.environ["MURFEY_DEMO_PASSWORD"],
                },
                timeout=10,
            )
            response.raise_for_status()
            return {"Authorization": f"Bearer {response.json()['access_token']}"}
        except requests.ConnectionError:
            time.sleep(2)
    sys.exit(f"Could not reach the Murfey server at {SERVER}")


def main():
    headers = _log_in()

    session_id = requests.post(
        f"{SERVER}{url_path_for('session_info.router', 'create_session', instrument_name=INSTRUMENT)}",
        json={"visit": VISIT, "name": "Cassette layout demonstration"},
        headers=headers,
        timeout=30,
    ).json()
    print(f"Created Murfey session {session_id} for visit {VISIT} on {INSTRUMENT}")

    activated = requests.post(
        f"{SERVER}{url_path_for('api.instrument.router', 'activate_instrument_server_for_session', instrument_name=INSTRUMENT, session_id=session_id)}",
        headers=headers,
        timeout=30,
    ).json()
    if activated is not True:
        sys.exit(f"Linking the instrument server failed: {activated!r}")
    print("Linked the instrument server to the session")

    result = requests.post(
        f"{SERVER}{url_path_for('api.instrument.router', 'export_cassette_layout', visit_name=VISIT, session_id=session_id)}",
        headers=headers,
        timeout=60,
    ).json()
    print("Murfey server replied:")
    print(json.dumps(result, indent=2))
    if not result.get("success"):
        sys.exit(1)

    csv_file = LAYOUT_DIR / VISIT / "cassette_layout.csv"
    print(f"\n{csv_file} as written by the instrument server:\n")
    print(csv_file.read_text())


if __name__ == "__main__":
    main()
