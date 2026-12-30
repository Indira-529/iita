from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EvidenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    incident_id: int
    run_number: int
    kind: str
    status: str
    note: str | None
    collected_at: datetime
    data: dict | None

    quality: str
    quality_reason: str