from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import Incident, User
from app.schemas.incident import IncidentOut

router = APIRouter(prefix="/api/incidents", tags=["incidents"])


@router.get("", response_model=list[IncidentOut])
def list_incidents(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Any logged-in user (administrator, engineer or viewer) may read incidents."""
    incidents = db.scalars(select(Incident).order_by(Incident.created_at.desc())).all()
    return [
        IncidentOut(
            id=i.id,
            incident_number=i.incident_number,
            server_name=i.server.name,
            incident_type=i.incident_type,
            severity=i.severity,
            status=i.status,
            assigned_team=i.assigned_team,
            cpu_usage=i.cpu_usage,
            ram_usage=i.ram_usage,
            created_at=i.created_at,
        )
        for i in incidents
    ]
