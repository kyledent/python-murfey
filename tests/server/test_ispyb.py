from unittest import mock

from ispyb.sqlalchemy import (
    BLSample,
    BLSession,
    Container,
    DataCollectionGroup,
    Proposal,
)
from pytest import mark
from sqlalchemy import select
from sqlalchemy.orm import Session

from murfey.server.ispyb import (
    TransportManager,
    get_cassette_slots,
    get_proposal_id,
    get_session_id,
)
from tests.conftest import ExampleVisit, get_or_create_db_entry


def test_get_session_id(
    ispyb_db_session: Session,
):
    # Manually get the BLSession ID for comparison
    bl_session_id = (
        ispyb_db_session.execute(
            select(BLSession)
            .join(Proposal)
            .where(BLSession.proposalId == Proposal.proposalId)
            .where(BLSession.beamLineName == ExampleVisit.instrument_name)
            .where(Proposal.proposalCode == ExampleVisit.proposal_code)
            .where(Proposal.proposalNumber == str(ExampleVisit.proposal_number))
            .where(BLSession.visit_number == ExampleVisit.visit_number)
        )
        .scalar_one()
        .sessionId
    )

    # Test function
    result = get_session_id(
        microscope=ExampleVisit.instrument_name,
        proposal_code=ExampleVisit.proposal_code,
        proposal_number=str(ExampleVisit.proposal_number),
        visit_number=str(ExampleVisit.visit_number),
        db=ispyb_db_session,
    )
    assert bl_session_id == result


def test_get_proposal_id(
    ispyb_db_session: Session,
):
    # Manually query the Proposal ID
    proposal_id = (
        ispyb_db_session.execute(
            select(Proposal)
            .where(Proposal.proposalCode == ExampleVisit.proposal_code)
            .where(Proposal.proposalNumber == str(ExampleVisit.proposal_number))
        )
        .scalar_one()
        .proposalId
    )

    # Test function
    result = get_proposal_id(
        proposal_code=ExampleVisit.proposal_code,
        proposal_number=str(ExampleVisit.proposal_number),
        db=ispyb_db_session,
    )
    assert proposal_id == result


@mark.skip
def test_get_sub_samples_from_visit():
    pass


@mark.skip
def test_get_all_ongoing_visits():
    pass


@mock.patch("workflows.transport.pika_transport.PikaTransport")
def test_update_data_collection_group(mock_transport, ispyb_db_session: Session):
    # Manually get the BLSession ID for comparison
    bl_session_id = (
        ispyb_db_session.execute(
            select(BLSession)
            .join(Proposal)
            .where(BLSession.proposalId == Proposal.proposalId)
            .where(BLSession.beamLineName == ExampleVisit.instrument_name)
            .where(Proposal.proposalCode == ExampleVisit.proposal_code)
            .where(Proposal.proposalNumber == str(ExampleVisit.proposal_number))
            .where(BLSession.visit_number == ExampleVisit.visit_number)
        )
        .scalar_one()
        .sessionId
    )
    # Insert data collection group
    get_or_create_db_entry(
        session=ispyb_db_session,
        table=DataCollectionGroup,
        insert_kwargs={
            "dataCollectionGroupId": 1,
            "sessionId": bl_session_id,
            "experimentTypeId": 1,
        },
    )

    transport_manager = TransportManager("PikaTransport")
    with mock.patch("murfey.server.ispyb.ISPyBSession", return_value=ispyb_db_session):
        transport_manager.do_update_data_collection_group(
            record=DataCollectionGroup(dataCollectionGroupId=1, experimentTypeId=2)
        )

    final_dcg_entry = get_or_create_db_entry(
        session=ispyb_db_session,
        table=DataCollectionGroup,
        lookup_kwargs={"dataCollectionGroupId": 1},
    )
    assert final_dcg_entry.experimentTypeId == 2


def test_get_cassette_slots(
    ispyb_db_session: Session,
):
    bl_session = ispyb_db_session.execute(
        select(BLSession)
        .join(Proposal)
        .where(BLSession.proposalId == Proposal.proposalId)
        .where(BLSession.beamLineName == ExampleVisit.instrument_name)
        .where(Proposal.proposalCode == ExampleVisit.proposal_code)
        .where(Proposal.proposalNumber == str(ExampleVisit.proposal_number))
        .where(BLSession.visit_number == ExampleVisit.visit_number)
    ).scalar_one()
    other_bl_session = get_or_create_db_entry(
        session=ispyb_db_session,
        table=BLSession,
        lookup_kwargs={
            "proposalId": bl_session.proposalId,
            "beamLineName": ExampleVisit.instrument_name,
            "visit_number": ExampleVisit.visit_number + 1,
        },
    )

    # Containers as pushed by sample shipping: grid boxes inside a puck
    puck = get_or_create_db_entry(
        session=ispyb_db_session,
        table=Container,
        insert_kwargs={
            "containerType": "Puck",
            "code": "PUCK-01",
            "sessionId": bl_session.sessionId,
        },
    )
    grid_box = get_or_create_db_entry(
        session=ispyb_db_session,
        table=Container,
        insert_kwargs={
            "containerType": "Grid Box",
            "code": "GB-07",
            "sessionId": bl_session.sessionId,
            "parentContainerId": puck.containerId,
        },
    )
    loose_grid_box = get_or_create_db_entry(
        session=ispyb_db_session,
        table=Container,
        insert_kwargs={
            "containerType": "Grid Box",
            "sessionId": bl_session.sessionId,
        },
    )
    other_visit_grid_box = get_or_create_db_entry(
        session=ispyb_db_session,
        table=Container,
        insert_kwargs={
            "containerType": "Grid Box",
            "sessionId": other_bl_session.sessionId,
        },
    )

    # Grids: two assigned to slots, one unassigned, one from another visit
    for container, name, location, slot, support in (
        (grid_box, "apoferritin", "2", 3, "Quantifoil gold, Holey carbon, 300 mesh"),
        (loose_grid_box, "ribosome", "1", 1, None),
        (grid_box, "spare", "4", None, None),
        (other_visit_grid_box, "elsewhere", "1", 2, None),
    ):
        get_or_create_db_entry(
            session=ispyb_db_session,
            table=BLSample,
            insert_kwargs={
                "containerId": container.containerId,
                "name": name,
                "location": location,
                "subLocation": slot,
                "support": support,
            },
        )

    slots = get_cassette_slots(
        microscope=ExampleVisit.instrument_name,
        proposal_code=ExampleVisit.proposal_code,
        proposal_number=str(ExampleVisit.proposal_number),
        visit_number=str(ExampleVisit.visit_number),
        db=ispyb_db_session,
    )

    assert [(s.slot, s.sample_name) for s in slots] == [
        (1, "ribosome"),
        (3, "apoferritin"),
    ]
    assert slots[0].puck_id is None
    assert slots[0].support is None
    assert slots[1].support == "Quantifoil gold, Holey carbon, 300 mesh"
    assert slots[1].position_in_grid_box == "2"
    assert slots[1].grid_box_code == "GB-07"
    assert slots[1].puck_id == puck.containerId
    assert slots[1].puck_code == "PUCK-01"


def test_get_cassette_slots_without_ispyb():
    assert (
        get_cassette_slots(
            microscope=ExampleVisit.instrument_name,
            proposal_code=ExampleVisit.proposal_code,
            proposal_number=str(ExampleVisit.proposal_number),
            visit_number=str(ExampleVisit.visit_number),
            db=None,
        )
        == []
    )
