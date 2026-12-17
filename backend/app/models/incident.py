from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Incident(Base):
    """One problem reported on one server."""
    __tablename__ = "incidents"

    id: Mapped[int] = mapped_column(primary_key=True)
    incident_number: Mapped[str] = mapped_column(String(20), unique=True, index=True)  # INC-1001
    server_id: Mapped[int] = mapped_column(ForeignKey("servers.id"))
    incident_type: Mapped[str] = mapped_column(String(50))     # e.g. High CPU Usage
    severity: Mapped[str] = mapped_column(String(20))          # Critical / High / Medium / Low
    status: Mapped[str] = mapped_column(String(30), default="Open", index=True)
    assigned_team: Mapped[str | None] = mapped_column(String(80))
    description: Mapped[str | None] = mapped_column(Text)
    cpu_usage: Mapped[float | None] = mapped_column(Float)     # reading when the alert arrived
    ram_usage: Mapped[float | None] = mapped_column(Float)
    source: Mapped[str] = mapped_column(String(20), default="api")  # api / webhook / simulator / lab / seed
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    server = relationship("Server", back_populates="incidents")
    evidence = relationship(
    "IncidentEvidence",
    back_populates="incident",
    cascade="all, delete-orphan"
)

    @property
    def server_name(self) -> str:
        """Lets the API show the server's name without a separate lookup. No database change."""
        return self.server.name
