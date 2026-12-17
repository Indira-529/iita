from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import DUMMY_HASH, create_access_token, verify_password
from app.db.session import get_db
from app.models import User
from app.schemas.auth import LoginRequest, TokenOut, UserOut
from app.services.audit import log_action

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=TokenOut)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == body.username))
    password_ok = verify_password(body.password, user.hashed_password if user else DUMMY_HASH)

    if user is None or not password_ok or not user.is_active:
        log_action(db, "login_failed", details={"username": body.username[:50]})
        # Same message for every failure, so attackers cannot learn which usernames exist.
        raise HTTPException(status_code=401, detail="Incorrect username or password")

    log_action(db, "login_success", user_id=user.id, entity_type="user", entity_id=str(user.id))
    return TokenOut(
        access_token=create_access_token(user.id, user.role),
        user=UserOut.model_validate(user),
    )


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
