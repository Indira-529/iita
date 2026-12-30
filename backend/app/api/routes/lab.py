"""Simulated incidents for demonstrations. This only creates a record in the database;
it does not touch the computer. (The real fault generator is testbed/run_fault.py.)"""
import random

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.roles import ADMIN, ENGINEER
from app.db.session import get_db
from app.models import User
from app.schemas.incident import IncidentCreate, IncidentDetail
from app.services.incidents import DuplicateIncident, create_incident
from app.services.investigation import investigate_in_background

router = APIRouter(prefix="/api/lab", tags=["incident lab"])

TEMPLATES = [
    {
        "incident_type": "High CPU Usage", "severity": "Critical", "team": "Server Support",
        "cpu": (90, 99), "ram": (55, 80),
        "text": "Simulated incident: CPU stayed above 90% on the test server.",
    },
    {
        "incident_type": "High Memory Usage", "severity": "High", "team": "Server Support",
        "cpu": (35, 70), "ram": (88, 97),
        "text": "Simulated incident: memory usage is close to the limit.",
    },
    {
        "incident_type": "Application Service Failure", "severity": "High", "team": "Application Support",
        "cpu": (5, 30), "ram": (40, 60),
        "text": "Simulated incident: the test application service stopped responding.",
    },
]


@router.post("/simulate", response_model=IncidentDetail, status_code=201)
def simulate_incident(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(ADMIN, ENGINEER)),
):
    template = random.choice(TEMPLATES)
    data = IncidentCreate(
        server="TEST-SERVER-01",
        incident_type=template["incident_type"],
        severity=template["severity"],
        assigned_team=template["team"],
        description=template["text"],
        cpu_usage=round(random.uniform(*template["cpu"]), 1),
        ram_usage=round(random.uniform(*template["ram"]), 1),
    )
    try:
        incident = create_incident(db, data, source="simulator", actor_user_id=user.id)
    except DuplicateIncident as error:
        raise HTTPException(status_code=409, detail=f"Incident {error} already exists")
    background_tasks.add_task(investigate_in_background, incident.id)
    return IncidentDetail.model_validate(incident)
