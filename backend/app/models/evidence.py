from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class EvidenceItem(Base):
    """One piece of evidence collected for an incident (for example "processes").
    Each investigation run adds a new set, so earlier readings are never overwritten."""
    __tablename__ = "evidence_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id"), index=True)
    run_number: Mapped[int] = mapped_column(default=1)
    kind: Mapped[str] = mapped_column(String(30))        # system, processes, app_health, ...
    status: Mapped[str] = mapped_column(String(20))      # ok / unavailable / error
    note: Mapped[str | None] = mapped_column(Text)       # why it is unavailable or failed
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    data: Mapped[dict | None] = mapped_column(JSON)
