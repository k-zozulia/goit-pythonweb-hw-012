import pytest
from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.crud.users import (
    get_user_by_email,
    get_user_by_username,
    create_user,
    update_user,
    verify_user_email,
    update_password,
)
from app.schemas import UserCreate, UserUpdate
from app.auth_service import get_password_hash


def test_get_user_by_email(db: Session, user):
    """Test retrieving user by email"""
    result = get_user_by_email(db, user.email)
    assert result.id == user.id
    assert result.email == user.email


def test_get_user_by_email_not_found(db: Session):
    """Test retrieving non-existent user by email"""
    result = get_user_by_email(db, "nonexistent@example.com")
    assert result is None


def test_get_user_by_username(db: Session, user):
    """Test retrieving user by username"""
    result = get_user_by_username(db, user.username)
    assert result.id == user.id


def test_get_user_by_username_not_found(db: Session):
    """Test retrieving non-existent user by username"""
    result = get_user_by_username(db, "nonexistent")
    assert result is None


def test_create_user(db: Session):
    """Test creating a new user"""
    user_data = UserCreate(
        email="newuser@example.com",
        username="newuser",
        password="newpassword",
        role="user",
    )
    result = create_user(db, user_data)
    assert result.email == user_data.email
    assert result.username == user_data.username
    assert result.is_verified is False


def test_create_user_duplicate_email(db: Session, user):
    """Test creating user with duplicate email"""
    user_data = UserCreate(
        email=user.email, username="different", password="password", role="user"
    )
    with pytest.raises(HTTPException) as exc:
        create_user(db, user_data)
    assert exc.value.status_code == 409
    assert "email already exists" in exc.value.detail


def test_create_user_duplicate_username(db: Session, user):
    """Test creating user with duplicate username"""
    user_data = UserCreate(
        email="different@example.com",
        username=user.username,
        password="password",
        role="user",
    )
    with pytest.raises(HTTPException) as exc:
        create_user(db, user_data)
    assert exc.value.status_code == 409
    assert "username already exists" in exc.value.detail


def test_create_user_invalid_role(db: Session):
    """Test creating user with invalid role"""
    user_data = UserCreate(
        email="invalid@example.com",
        username="invalid",
        password="password",
        role="invalid",
    )
    with pytest.raises(HTTPException) as exc:
        create_user(db, user_data)
    assert exc.value.status_code == 400
    assert "Invalid role" in exc.value.detail


def test_update_user(db: Session, user):
    """Test updating existing user"""
    update_data = UserUpdate(username="updateduser")
    result = update_user(db, user.id, update_data)
    assert result.username == "updateduser"


def test_update_user_not_found(db: Session):
    """Test updating non-existent user"""
    update_data = UserUpdate(username="updated")
    result = update_user(db, 999, update_data)
    assert result is None


def test_verify_user_email(db: Session, user):
    """Test verifying user email"""
    user.is_verified = False
    db.commit()

    result = verify_user_email(db, user.email)
    assert result.is_verified is True


def test_verify_user_email_already_verified(db: Session, user):
    """Test verifying already verified email"""
    result = verify_user_email(db, user.email)
    assert result.is_verified is True


def test_verify_user_email_not_found(db: Session):
    """Test verifying non-existent email"""
    result = verify_user_email(db, "nonexistent@example.com")
    assert result is None


def test_update_password(db: Session, user):
    """Test updating user password"""
    new_hash = get_password_hash("newpassword")
    result = update_password(db, user.id, new_hash)
    assert result.hashed_password == new_hash


def test_update_password_not_found(db: Session):
    """Test updating password for non-existent user"""
    result = update_password(db, 999, "newhash")
    assert result is None
