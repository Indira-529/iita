from datetime import datetime

from pydantic import BaseModel


class IncidentOut(BaseModel):
    """The shape of an incident as the API sends it to the frontend."""
    id: int
    incident_number: str
    server_name: str
    incident_type: str
    severity: str
    status: str
    assigned_team: str | None
    cpu_usage: float | None
    ram_usage: float | None
    created_at: datetime
