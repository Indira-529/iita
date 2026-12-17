from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.roles import ALL_ROLES


class LoginRequest(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    email: str
    role: str
    is_active: bool


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


def _check_password(value: str) -> str:
    if len(value) < 8:
        raise ValueError("Password must be at least 8 characters")
    if len(value.encode("utf-8")) > 72:
        raise ValueError("Password is too long (72 bytes maximum)")
    return value


def _check_role(value: str) -> str:
    if value not in ALL_ROLES:
        raise ValueError(f"Role must be one of: {', '.join(ALL_ROLES)}")
    return value


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$")
    email: str = Field(min_length=5, max_length=120, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str
    role: str = "viewer"

    @field_validator("password")
    @classmethod
    def password_ok(cls, value):
        return _check_password(value)

    @field_validator("role")
    @classmethod
    def role_ok(cls, value):
        return _check_role(value)


class UserUpdate(BaseModel):
    role: str | None = None
    is_active: bool | None = None

    @field_validator("role")
    @classmethod
    def role_ok(cls, value):
        return value if value is None else _check_role(value)
