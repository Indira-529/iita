from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Incident, Server
from app.schemas.incident import IncidentCreate
from app.services.audit import log_action

DEFAULT_TEAM = "Server Support"


class DuplicateIncident(Exception):
    """Raised when an incident number already exists."""


def next_number_from(existing: list[str]) -> str:
    """INC-1001, INC-1002 ... picks the number after the highest existing one."""
    highest = 1000
    for number in existing:
        suffix = number[4:] if number.startswith("INC-") else ""
        if suffix.isdigit():
            highest = max(highest, int(suffix))
    return f"INC-{highest + 1}"


def create_incident(
    db: Session, data: IncidentCreate, source: str, actor_user_id: int | None
) -> Incident:
    """The single place where incidents are created, whatever their source."""
    # Servers we have not seen before are registered automatically.
    server = db.scalar(select(Server).where(Server.name == data.server))
    if server is None:
        server = Server(name=data.server, environment="test")
        db.add(server)
        db.flush()

    if data.incident_number:
        number = data.incident_number
        if db.scalar(select(Incident.id).where(Incident.incident_number == number)) is not None:
            db.rollback()
            raise DuplicateIncident(number)
    else:
        number = next_number_from(list(db.scalars(select(Incident.incident_number))))

    incident = Incident(
        incident_number=number,
        server_id=server.id,
        incident_type=data.incident_type,
        severity=data.severity,
        status="Open",
        assigned_team=data.assigned_team or DEFAULT_TEAM,
        description=data.description,
        cpu_usage=data.cpu_usage,
        ram_usage=data.ram_usage,
        source=source,
    )
    db.add(incident)
    try:
        db.commit()
    except IntegrityError:           # two requests chose the same number at the same moment
        db.rollback()
        raise DuplicateIncident(number)
    db.refresh(incident)

    log_action(db, "incident_created", user_id=actor_user_id, entity_type="incident",
               entity_id=incident.incident_number,
               details={"source": source, "server": data.server, "type": data.incident_type})
    return incident
