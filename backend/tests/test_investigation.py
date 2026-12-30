"""Tests for the investigation workflow, using a temporary in-memory database (no PostgreSQL)."""
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401  (registers every table)
from app.core.config import settings
from app.db.base import Base
from app.models import EvidenceItem, Incident, Server
from app.services import collectors, investigation


@pytest.fixture()
def db():
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def make_incident(db, server_name):
    server = Server(name=server_name, environment="test")
    db.add(server)
    db.flush()
    incident = Incident(
        incident_number="INC-1001", server_id=server.id, incident_type="High CPU Usage",
        severity="Critical", status="Open",
    )
    db.add(incident)
    db.commit()
    return incident


def test_unknown_server_gets_an_honest_coverage_note(db):
    incident = make_incident(db, "SOME-OTHER-SERVER")
    investigation.run_investigation(db, incident)
    items = db.scalars(select(EvidenceItem)).all()
    assert len(items) == 1
    assert items[0].kind == "coverage"
    assert items[0].status == "unavailable"
    assert incident.status == "Open"


def test_each_collector_result_is_recorded_separately(db, monkeypatch):
    def boom():
        raise ValueError("broken collector")

    def not_here():
        raise collectors.CollectorUnavailable("not on this computer")

    monkeypatch.setattr(investigation, "COLLECTORS", [
        ("system", lambda: {"cpu_percent": 12.0}),
        ("services", not_here),
        ("event_log", boom),
    ])
    incident = make_incident(db, settings.local_server_name)
    investigation.run_investigation(db, incident)

    by_kind = {i.kind: i for i in db.scalars(select(EvidenceItem)).all()}
    assert by_kind["system"].status == "ok"
    assert by_kind["system"].data == {"cpu_percent": 12.0}
    assert by_kind["services"].status == "unavailable"
    assert by_kind["event_log"].status == "error"   # one failure did not stop the others


def test_running_again_adds_a_new_run_and_keeps_the_old_one(db, monkeypatch):
    monkeypatch.setattr(investigation, "COLLECTORS", [("system", lambda: {"cpu_percent": 1.0})])
    incident = make_incident(db, settings.local_server_name)
    first = investigation.run_investigation(db, incident)
    second = investigation.run_investigation(db, incident)
    assert (first, second) == (1, 2)
    assert len(db.scalars(select(EvidenceItem)).all()) == 2
