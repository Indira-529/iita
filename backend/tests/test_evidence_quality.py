
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app.api.routes.incidents import _evidence_quality


def make_evidence(
    kind="system",
    status="ok",
    data=None,
    collected_at=None,
):
    return SimpleNamespace(
        kind=kind,
        status=status,
        data=data if data is not None else {"cpu": 50},
        collected_at=collected_at or datetime.now(timezone.utc),
    )


def test_failed_collection_is_missing():
    item = make_evidence(status="unavailable")

    quality, reason = _evidence_quality(item)

    assert quality == "Missing"
    assert "failed" in reason.lower()


def test_empty_data_is_missing():
    item = make_evidence(data={})

    quality, reason = _evidence_quality(item)

    assert quality == "Missing"


def test_recent_evidence_is_present():
    item = make_evidence(
        collected_at=datetime.now(timezone.utc)
    )

    quality, reason = _evidence_quality(item)

    assert quality == "Present"


def test_old_evidence_is_old():
    item = make_evidence(
        collected_at=datetime.now(timezone.utc) - timedelta(minutes=10)
    )

    quality, reason = _evidence_quality(item)

    assert quality == "Old"


def test_recent_application_log_is_present():
    recent_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    item = make_evidence(
        kind="app_log",
        data={"lines": [f"{recent_time} TestApp is running"]},
    )

    quality, reason = _evidence_quality(item)

    assert quality == "Present"


def test_old_application_log_is_old():
    old_time = (datetime.now() - timedelta(hours=25)).strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    item = make_evidence(
        kind="app_log",
        data={"lines": [f"{old_time} TestApp started"]},
    )

    quality, reason = _evidence_quality(item)

    assert quality == "Old"


def test_unreadable_application_log_is_missing():
    item = make_evidence(
        kind="app_log",
        data={"lines": ["No timestamp available"]},
    )

    quality, reason = _evidence_quality(item)

    assert quality == "Missing"
