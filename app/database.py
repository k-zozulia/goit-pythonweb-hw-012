from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from decouple import config
import os

if os.getenv("TESTING") == "true":
    SQLALCHEMY_DATABASE_URL = config(
        "TESTING_DATABASE_URL", default="sqlite:///./test.db"
    )
else:
    SQLALCHEMY_DATABASE_URL = config("DATABASE_URL")

connect_args = {}
if "sqlite" in SQLALCHEMY_DATABASE_URL:
    connect_args = {"check_same_thread": False}

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True if "postgresql" in SQLALCHEMY_DATABASE_URL else False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """Provide a database session for dependency injection.

    Yields:
        Session: The database session.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
