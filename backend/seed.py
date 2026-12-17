"""Adds one test server and one sample incident so you can see data end to end.
Safe to run more than once."""
from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import Incident, Server


def main():
    db = SessionLocal()
    try:
        server = db.scalar(select(Server).where(Server.name == "TEST-SERVER-01"))
        if server is None:
            server = Server(name="TEST-SERVER-01", ip_address="127.0.0.1", environment="test")
            db.add(server)
            db.flush()          # gives the server an id before we use it
        exists = db.scalar(select(Incident).where(Incident.incident_number == "INC-1001"))
        if exists is None:
            db.add(Incident(
                incident_number="INC-1001",
                server_id=server.id,
                incident_type="High CPU Usage",
                severity="Critical",
                status="Open",
                assigned_team="Server Support",
                description="Sample incident created by seed.py",
                cpu_usage=98.0,
                ram_usage=75.0,
                source="seed",
            ))
        db.commit()
        print("Seed complete.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
