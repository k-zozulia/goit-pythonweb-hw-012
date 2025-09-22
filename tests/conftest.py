import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from datetime import date
import os

os.environ["TESTING"] = "true"

from app.main import app
from app.database import Base, get_db
from app.models import User, Contact
from app.auth_service import get_password_hash, create_access_token

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

test_engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    """Override for dependency injection in tests"""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="function")
def client():
    """Create FastAPI test client"""
    Base.metadata.create_all(bind=test_engine)
    yield TestClient(app)
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture(scope="function")
def db():
    """Create new database session for each test"""
    Base.metadata.create_all(bind=test_engine)
    db_session = TestingSessionLocal()
    try:
        yield db_session
    finally:
        db_session.close()
        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def user(db):
    """Create test user"""
    hashed_password = get_password_hash("testpassword123")
    user = User(
        email="test@example.com",
        username="testuser",
        hashed_password=hashed_password,
        is_verified=True,
        role="user",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def admin_user(db):
    """Create test admin user"""
    hashed_password = get_password_hash("adminpassword123")
    admin = User(
        email="admin@example.com",
        username="adminuser",
        hashed_password=hashed_password,
        is_verified=True,
        role="admin",
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin


@pytest.fixture
def user_token(user):
    """Create token for test user"""
    return create_access_token(data={"sub": user.email})


@pytest.fixture
def admin_token(admin_user):
    """Create token for admin user"""
    return create_access_token(data={"sub": admin_user.email})


@pytest.fixture
def contact(db, user):
    """Create test contact"""
    contact = Contact(
        first_name="John",
        last_name="Doe",
        email="john@example.com",
        phone_number="1234567890",
        birth_date=date(1990, 1, 1),
        additional_data="Test contact",
        owner_id=user.id,
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact


def pytest_sessionfinish(session, exitstatus):
    """Clean up environment variables after test session completion"""
    if "TESTING" in os.environ:
        del os.environ["TESTING"]
