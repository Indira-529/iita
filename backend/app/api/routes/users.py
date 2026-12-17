from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.roles import ADMIN
from app.core.security import hash_password
from app.db.session import get_db
from app.models import User
from app.schemas.auth import UserCreate, UserOut, UserUpdate
from app.services.audit import log_action

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), admin: User = Depends(require_roles(ADMIN))):
    return db.scalars(select(User).order_by(User.id)).all()


@router.post("", response_model=UserOut, status_code=201)
def create_user(
    body: UserCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(ADMIN)),
):
    clash = db.scalar(select(User).where((User.username == body.username) | (User.email == body.email)))
    if clash is not None:
        raise HTTPException(status_code=409, detail="Username or email already exists")
    user = User(
        username=body.username,
        email=body.email,
        hashed_password=hash_password(body.password),
        role=body.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    log_action(db, "user_created", user_id=admin.id, entity_type="user", entity_id=str(user.id),
               details={"username": user.username, "role": user.role})
    return user


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    body: UserUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(ADMIN)),
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == admin.id:
        # Stops the only administrator from locking themselves out.
        raise HTTPException(status_code=400, detail="You cannot change your own role or status")

    changes = {}
    if body.role is not None and body.role != user.role:
        changes["role"] = {"from": user.role, "to": body.role}
        user.role = body.role
    if body.is_active is not None and body.is_active != user.is_active:
        changes["is_active"] = {"from": user.is_active, "to": body.is_active}
        user.is_active = body.is_active
    db.commit()
    db.refresh(user)
    if changes:
        log_action(db, "user_updated", user_id=admin.id, entity_type="user",
                   entity_id=str(user.id), details=changes)
    return user
