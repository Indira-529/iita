"""Where existing monitoring tools (or the Incident Lab) send incidents.
They authenticate with a secret API key in the X-API-Key header, not with a user login."""
import secrets

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.schemas.incident import IncidentDetail, WebhookIncident
from app.services.incidents import DuplicateIncident, create_incident
from app.services.investigation import investigate_in_background

router = APIRouter(prefix="/api/webhooks", tags=["webhooks"])


def check_api_key(x_api_key: str | None = Header(default=None)) -> None:
    expected = settings.ingest_api_key
    if not expected:
        raise HTTPException(status_code=503, detail="Ingestion is not configured (INGEST_API_KEY is empty)")
    # compare_digest takes the same time whether the key is nearly right or completely wrong
    if x_api_key is None or not secrets.compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="Invalid API key")


@router.post("/incidents", response_model=IncidentDetail, status_code=201)
def receive_incident(
    body: WebhookIncident,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    _key: None = Depends(check_api_key),
):
    try:
        incident = create_incident(db, body, source=body.source, actor_user_id=None)
    except DuplicateIncident as error:
        raise HTTPException(status_code=409, detail=f"Incident {error} already exists")
    # The investigation starts by itself as soon as the incident is received.
    background_tasks.add_task(investigate_in_background, incident.id)
    return IncidentDetail.model_validate(incident)
