"""Tests for incident rules. They need no database."""
import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.api.routes.webhooks import check_api_key
from app.core.config import settings
from app.schemas.incident import IncidentCreate, WebhookIncident
from app.services.incidents import next_number_from


def valid_payload(**changes):
    data = {
        "server": "TEST-SERVER-01",
        "incident_type": "High CPU Usage",
        "severity": "Critical",
        "cpu_usage": 98,
        "ram_usage": 75,
    }
    data.update(changes)
    return data


def test_valid_incident_is_accepted():
    incident = IncidentCreate(**valid_payload())
    assert incident.server == "TEST-SERVER-01"


def test_cpu_above_100_is_rejected():
    with pytest.raises(ValidationError):
        IncidentCreate(**valid_payload(cpu_usage=120))


def test_unknown_severity_is_rejected():
    with pytest.raises(ValidationError):
        IncidentCreate(**valid_payload(severity="Catastrophic"))


def test_unknown_incident_type_is_rejected():
    with pytest.raises(ValidationError):
        IncidentCreate(**valid_payload(incident_type="Coffee Machine Broken"))


def test_webhook_source_defaults_to_webhook():
    assert WebhookIncident(**valid_payload()).source == "webhook"


def test_numbering_continues_after_the_highest():
    assert next_number_from(["INC-1001", "INC-1005", "OTHER-9"]) == "INC-1006"


def test_numbering_starts_at_1001():
    assert next_number_from([]) == "INC-1001"


def test_api_key_rules(monkeypatch):
    monkeypatch.setattr(settings, "ingest_api_key", "secret-key")
    assert check_api_key("secret-key") is None
    with pytest.raises(HTTPException) as wrong:
        check_api_key("wrong-key")
    assert wrong.value.status_code == 401
    with pytest.raises(HTTPException) as missing:
        check_api_key(None)
    assert missing.value.status_code == 401


def test_ingestion_refused_when_key_not_configured(monkeypatch):
    monkeypatch.setattr(settings, "ingest_api_key", "")
    with pytest.raises(HTTPException) as error:
        check_api_key("anything")
    assert error.value.status_code == 503
