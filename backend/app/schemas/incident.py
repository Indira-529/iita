from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


IncidentType = Literal["High CPU Usage", "High Memory Usage", "Application Service Failure"]
Severity = Literal["Critical", "High", "Medium", "Low"]


class IncidentOut(BaseModel):
    """An incident as the API sends it to the website (list view)."""
    model_config = ConfigDict(from_attributes=True)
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


class IncidentDetail(IncidentOut):
    """Everything about one incident."""
    description: str | None
    source: str
    closed_at: datetime | None


class IncidentCreate(BaseModel):
    """What a monitoring tool, the simulator or an engineer sends to create an incident."""
    incident_number: str | None = Field(default=None, pattern=r"^[A-Za-z0-9_-]{3,20}$")
    server: str = Field(min_length=1, max_length=80)
    incident_type: IncidentType
    severity: Severity
    assigned_team: str | None = Field(default=None, max_length=80)
    description: str | None = Field(default=None, max_length=2000)
    cpu_usage: float | None = Field(default=None, ge=0, le=100)
    ram_usage: float | None = Field(default=None, ge=0, le=100)


class WebhookIncident(IncidentCreate):
    """Same as IncidentCreate, plus who is sending it."""
    source: Literal["webhook", "lab"] = "webhook"
