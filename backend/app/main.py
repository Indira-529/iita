from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.routes import auth, incidents, lab, users, webhooks
from app.core.config import settings
from app.db.session import get_db

app = FastAPI(title="IITA - Intelligent IT Incident Automation")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(incidents.router)
app.include_router(webhooks.router)
app.include_router(lab.router)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "IITA backend"}


@app.get("/api/health/db")
def db_health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}
