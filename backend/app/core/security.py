"""Password hashing and login tokens.

- A password is never stored. We store a bcrypt hash, which cannot be reversed.
- After a correct login we give the browser a signed token (JWT). The browser sends
  it back with every request, and the backend checks the signature and expiry.
"""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import settings

ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    data = password.encode("utf-8")
    if len(data) > 72:                      # bcrypt only reads the first 72 bytes
        raise ValueError("Password is too long (72 bytes maximum)")
    return bcrypt.hashpw(data, bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


# Used when a username does not exist, so a wrong username takes as long as a wrong password.
DUMMY_HASH = hash_password("not-a-real-password")


def create_access_token(user_id: int, role: str) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_minutes)
    payload = {"sub": str(user_id), "role": role, "exp": expires}
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    """Raises jwt.PyJWTError if the token is forged, damaged or expired."""
    return jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
