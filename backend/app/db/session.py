from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

# The engine is the connection to PostgreSQL.
engine = create_engine(settings.database_url, pool_pre_ping=True)

# A session is one "conversation" with the database.
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db():
    """FastAPI dependency: opens a session for each request and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
