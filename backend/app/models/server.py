from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Server(Base):
    """A machine we monitor (your laptop acts as TEST-SERVER-01)."""
    __tablename__ = "servers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    ip_address: Mapped[str | None] = mapped_column(String(45))
    environment: Mapped[str] = mapped_column(String(20), default="test")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    incidents = relationship("Incident", back_populates="server")
