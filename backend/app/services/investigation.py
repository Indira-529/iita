"""Runs an investigation: collects evidence for an incident and stores it."""
import logging
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal
from app.models import EvidenceItem, Incident
from app.services import collectors
from app.services.audit import log_action

logger = logging.getLogger(__name__)

# iita/backend/app/services/investigation.py -> parents[3] is the iita folder
DEFAULT_APP_LOG = Path(__file__).resolve().parents[3] / "testbed" / "logs" / "testapp.log"


def _app_log():
    path = Path(settings.app_log_path) if settings.app_log_path else DEFAULT_APP_LOG
    return collectors.collect_app_log(path)


def _services():
    names = [n.strip() for n in settings.watched_services.split(",") if n.strip()]
    return collectors.collect_services(names)


# (kind, function) in the order they run. Tests replace this list with fake collectors.
COLLECTORS = [
    ("system", collectors.collect_system),
    ("processes", collectors.collect_processes),
    ("app_health", lambda: collectors.collect_app_health(settings.testapp_url)),
    ("services", _services),
    ("app_log", _app_log),
    ("event_log", collectors.collect_event_log),
]


def _now():
    return datetime.now(timezone.utc)


def run_investigation(db: Session, incident: Incident, actor_user_id: int | None = None) -> int:
    """Collect evidence once and store it as a new run. Returns the run number."""
    last_run = db.scalar(
        select(func.max(EvidenceItem.run_number)).where(EvidenceItem.incident_id == incident.id)
    )
    run_number = (last_run or 0) + 1

    incident.status = "Investigating"
    db.commit()

    if incident.server_name != settings.local_server_name:
        # Be honest: we cannot look at a machine we are not running on.
        db.add(EvidenceItem(
            incident_id=incident.id, run_number=run_number, kind="coverage",
            status="unavailable", collected_at=_now(),
            note=(f"IITA collects evidence only from the machine it runs on "
                  f"({settings.local_server_name}). No collector is set up for {incident.server_name}."),
        ))
    else:
        for kind, collect in COLLECTORS:
            data, status, note = None, "ok", None
            try:
                data = collect()
            except collectors.CollectorUnavailable as error:
                status, note = "unavailable", str(error)
            except Exception as error:   # one broken collector must not stop the others
                status, note = "error", f"{type(error).__name__}: {error}"
            db.add(EvidenceItem(
                incident_id=incident.id, run_number=run_number, kind=kind,
                status=status, note=note, data=data, collected_at=_now(),
            ))
    db.commit()


    # Evidence collection is complete, but recovery has not been verified.
    if incident.status == "Investigating":
        incident.status = "Open"
        db.commit()

    log_action(db, "investigation_run", user_id=actor_user_id, entity_type="incident",

               entity_id=incident.incident_number, details={"run_number": run_number})
    return run_number


def investigate_in_background(incident_id: int) -> None:
    """Called after the API has already answered, so the sender is not kept waiting."""
    db = SessionLocal()
    try:
        incident = db.get(Incident, incident_id)
        if incident is not None:
            run_investigation(db, incident, actor_user_id=None)
    except Exception:
        logger.exception("Automatic investigation failed for incident id %s", incident_id)
    finally:
        db.close()
