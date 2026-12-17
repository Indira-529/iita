"""Tests for the security helpers. They need no database."""
import jwt
import pytest

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_hash_is_not_the_password_and_verifies():
    hashed = hash_password("CorrectHorse1")
    assert hashed != "CorrectHorse1"
    assert verify_password("CorrectHorse1", hashed)


def test_wrong_password_is_rejected():
    hashed = hash_password("CorrectHorse1")
    assert not verify_password("WrongPassword", hashed)


def test_password_over_72_bytes_is_refused():
    with pytest.raises(ValueError):
        hash_password("a" * 73)


def test_token_round_trip_keeps_user_and_role():
    token = create_access_token(7, "it_engineer")
    payload = decode_access_token(token)
    assert payload["sub"] == "7"
    assert payload["role"] == "it_engineer"


def test_tampered_token_is_rejected():
    token = create_access_token(7, "viewer")
    broken = token[:-3] + ("abc" if not token.endswith("abc") else "xyz")
    with pytest.raises(jwt.PyJWTError):
        decode_access_token(broken)
