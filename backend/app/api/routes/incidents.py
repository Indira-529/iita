from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.roles import ADMIN, ENGINEER
from app.db.session import get_db
from app.models import Incident, User
from app.schemas.incident import IncidentCreate, IncidentDetail, IncidentOut
from app.services.incidents import DuplicateIncident, create_incident

router = APIRouter(prefix="/api/incidents", tags=["incidents"])


@router.get("", response_model=list[IncidentOut])
def list_incidents(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Any logged-in user may read incidents (newest first)."""
    incidents = db.scalars(select(Incident).order_by(Incident.created_at.desc())).all()
    return [IncidentOut.model_validate(i) for i in incidents]


@router.get("/{incident_id}", response_model=IncidentDetail)
def get_incident(
    incident_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    incident = db.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return IncidentDetail.model_validate(incident)


@router.post("", response_model=IncidentDetail, status_code=201)
def create_manual_incident(
    body: IncidentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(ADMIN, ENGINEER)),
):
    """An administrator or engineer logs an incident by hand."""
    try:
        incident = create_incident(db, body, source="api", actor_user_id=user.id)
    except DuplicateIncident as error:
        raise HTTPException(status_code=409, detail=f"Incident {error} already exists")
    return IncidentDetail.model_validate(incident)
