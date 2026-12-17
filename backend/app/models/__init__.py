# Importing every model here lets Alembic discover all tables.
from app.models.user import User
from app.models.server import Server
from app.models.incident import Incident
from app.models.audit_log import AuditLog

__all__ = ["User", "Server", "Incident", "AuditLog"]
