import pytest
from jose import jwt, JWTError
from sqlalchemy.orm import Session  # Added import for Session type hint
from app.auth_service import (
    verify_password,
    get_password_hash,
    create_email_token,
    create_access_token,
    verify_token,
    get_email_from_token,
    authenticate_user,
    create_password_reset_token,
    get_email_from_reset_token,
)
from fastapi import HTTPException


def test_verify_password():
    """Test password verification function"""
    hashed = get_password_hash("testpassword")
    assert verify_password("testpassword", hashed) is True
    assert verify_password("wrongpassword", hashed) is False


def test_create_email_token():
    """Test email token creation"""
    token = create_email_token({"sub": "test@example.com"})
    payload = jwt.decode(
        token, "testsecret", algorithms=["HS256"], options={"verify_signature": False}
    )
    assert payload["sub"] == "test@example.com"


def test_create_access_token():
    """Test access token creation"""
    token = create_access_token({"sub": "test@example.com"})
    payload = jwt.decode(
        token, "testsecret", algorithms=["HS256"], options={"verify_signature": False}
    )
    assert payload["sub"] == "test@example.com"


def test_verify_token():
    """Test JWT token verification"""
    token = create_access_token({"sub": "test@example.com"})
    credentials_exception = HTTPException(status_code=401)
    result = verify_token(token, credentials_exception)
    assert result.email == "test@example.com"


def test_verify_token_invalid():
    """Test verification of invalid token"""
    credentials_exception = HTTPException(status_code=401)
    with pytest.raises(HTTPException):
        verify_token("invalidtoken", credentials_exception)


def test_get_email_from_token():
    """Test extracting email from verification token"""
    token = create_email_token({"sub": "test@example.com"})
    result = get_email_from_token(token)
    assert result == "test@example.com"


def test_get_email_from_token_invalid():
    """Test invalid verification token handling"""
    with pytest.raises(HTTPException):
        get_email_from_token("invalid")


def test_authenticate_user(db: Session, user):
    """Test user authentication"""
    result = authenticate_user(db, user.email, "testpassword123")  # Fixed password
    assert result.id == user.id

    result = authenticate_user(db, user.email, "wrong")
    assert result is None

    result = authenticate_user(db, "wrong@email.com", "testpassword123")
    assert result is None


def test_create_password_reset_token():
    """Test password reset token creation"""
    token = create_password_reset_token({"sub": "test@example.com"})
    payload = jwt.decode(
        token, "testsecret", algorithms=["HS256"], options={"verify_signature": False}
    )
    assert payload["sub"] == "test@example.com"
    assert payload["scope"] == "password_reset"


def test_get_email_from_reset_token():
    """Test extracting email from password reset token"""
    token = create_password_reset_token({"sub": "test@example.com"})
    result = get_email_from_reset_token(token)
    assert result == "test@example.com"


def test_get_email_from_reset_token_invalid_scope():
    """Test password reset token with invalid scope"""
    token = create_access_token({"sub": "test@example.com"})
    with pytest.raises(HTTPException) as exc:
        get_email_from_reset_token(token)
    assert "Invalid token scope" in exc.value.detail


def test_get_email_from_reset_token_invalid():
    """Test invalid password reset token handling"""
    with pytest.raises(HTTPException):
        get_email_from_reset_token("invalid")
