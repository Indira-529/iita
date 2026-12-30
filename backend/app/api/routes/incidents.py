from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.roles import ADMIN, ENGINEER
from app.db.session import get_db
from app.models import EvidenceItem, Incident, User
from app.schemas.evidence import EvidenceOut
from app.schemas.incident import IncidentCreate, IncidentDetail, IncidentOut
from app.services.incidents import DuplicateIncident, create_incident
from app.services.investigation import investigate_in_background, run_investigation
from datetime import datetime, timedelta, timezone
router = APIRouter(prefix="/api/incidents", tags=["incidents"])


def _get_incident_or_404(db: Session, incident_id: int) -> Incident:
    incident = db.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident

def _evidence_quality(item: EvidenceItem) -> tuple[str, str]:
    # Collection failure means evidence is missing.
    if item.status != "ok" or not item.data:
        return "Missing", "Evidence collection failed or returned no usable data."

    # Check the actual timestamps inside application log entries.
    if item.kind == "app_log":
        lines = item.data.get("lines", [])

        if not lines:
            return "Missing", "No application log entries were collected."

        timestamps = []
        for line in lines:
            try:
                timestamps.append(datetime.fromisoformat(line[:19]))
            except (ValueError, TypeError):
                continue

        if not timestamps:
            return "Missing", "No readable timestamps found in application logs."

        latest_log_time = max(timestamps)

        if datetime.now() - latest_log_time > timedelta(hours=24):
            return "Old", "Latest application log entry is older than 24 hours."

        return "Present", "Recent application log entries are available."

    # Check when the other evidence was collected.
    if item.collected_at is None:
        return "Missing", "Evidence collection timestamp is unavailable."

    collected_at = item.collected_at
    if collected_at.tzinfo is None:
        collected_at = collected_at.replace(tzinfo=timezone.utc)

    age = datetime.now(timezone.utc) - collected_at

    if age > timedelta(minutes=5):
        return "Old", "Evidence was collected more than 5 minutes ago."

    return "Present", "Evidence was collected successfully and is recent."

def _latest_evidence(db: Session, incident_id: int) -> list[EvidenceOut]:
    latest = db.scalar(
        select(func.max(EvidenceItem.run_number)).where(
            EvidenceItem.incident_id == incident_id
        )
    )

    if latest is None:
        return []

    items = db.scalars(
        select(EvidenceItem)
        .where(
            EvidenceItem.incident_id == incident_id,
            EvidenceItem.run_number == latest
        )
        .order_by(EvidenceItem.id)
    ).all()

    results = []

    for item in items:
        quality, reason = _evidence_quality(item)

        evidence = EvidenceOut.model_validate({
    "id": item.id,
    "incident_id": item.incident_id,
    "run_number": item.run_number,
    "kind": item.kind,
    "status": item.status,
    "note": item.note,
    "collected_at": item.collected_at,
    "data": item.data,
    "quality": quality,
    "quality_reason": reason
})

        results.append(evidence)

    return results

@router.get("", response_model=list[IncidentOut])
def list_incidents(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Any logged-in user may read incidents (newest first)."""
    incidents = db.scalars(select(Incident).order_by(Incident.created_at.desc())).all()
    return [IncidentOut.model_validate(i) for i in incidents]


@router.get("/{incident_id}", response_model=IncidentDetail)
def get_incident(
    incident_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    return IncidentDetail.model_validate(_get_incident_or_404(db, incident_id))


@router.post("", response_model=IncidentDetail, status_code=201)
def create_manual_incident(
    body: IncidentCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(ADMIN, ENGINEER)),
):
    """An administrator or engineer logs an incident by hand."""
    try:
        incident = create_incident(db, body, source="api", actor_user_id=user.id)
    except DuplicateIncident as error:
        raise HTTPException(status_code=409, detail=f"Incident {error} already exists")
    background_tasks.add_task(investigate_in_background, incident.id)
    return IncidentDetail.model_validate(incident)


@router.get("/{incident_id}/evidence", response_model=list[EvidenceOut])
def get_evidence(
    incident_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    """The evidence from the most recent investigation run."""
    _get_incident_or_404(db, incident_id)
    return _latest_evidence(db, incident_id)


@router.post("/{incident_id}/investigate", response_model=list[EvidenceOut])
def investigate_again(
    incident_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(ADMIN, ENGINEER)),
):
    """Collect fresh evidence now (takes a few seconds) and return it."""
    incident = _get_incident_or_404(db, incident_id)
    run_investigation(db, incident, actor_user_id=user.id)
    return _latest_evidence(db, incident_id)
