from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException, status
from app import models, schemas
from app.auth_service import get_password_hash


def get_user_by_email(db: Session, email: str):
    """Retrieve a user by email.

    Args:
        db (Session): The database session.
        email (str): The email address of the user.

    Returns:
        models.User: The user object if found, else None.
    """
    return db.query(models.User).filter(models.User.email == email).first()


def get_user_by_username(db: Session, username: str):
    """Retrieve a user by username.

    Args:
        db (Session): The database session.
        username (str): The username of the user.

    Returns:
        models.User: The user object if found, else None.
    """
    return db.query(models.User).filter(models.User.username == username).first()


def create_user(db: Session, user: schemas.UserCreate):
    """Create a new user with hashed password.

    Raises HTTPException if email or username already exists.

    Args:
        db (Session): The database session.
        user (schemas.UserCreate): The user creation data.

    Returns:
        models.User: The created user object.

    Raises:
        HTTPException: If user with email or username already exists.
    """

    if user.role not in ["user", "admin"]:
        raise HTTPException(status_code=400, detail="Invalid role")

    existing_user = get_user_by_email(db, user.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email already exists",
        )

    existing_username = get_user_by_username(db, user.username)
    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this username already exists",
        )

    hashed_password = get_password_hash(user.password)
    db_user = models.User(
        email=user.email,
        username=user.username,
        hashed_password=hashed_password,
        role=user.role,
    )

    try:
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        return db_user
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="User already exists"
        )


def update_user(db: Session, user_id: int, user_update: schemas.UserUpdate):
    """Update an existing user's information.

    Args:
        db (Session): The database session.
        user_id (int): The ID of the user to update.
        user_update (schemas.UserUpdate): The user update data.

    Returns:
        models.User: The updated user object if found, else None.
    """
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if not db_user:
        return None

    update_data = user_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_user, field, value)

    db.commit()
    db.refresh(db_user)
    return db_user


def verify_user_email(db: Session, email: str):
    """Verify a user's email address.

    Args:
        db (Session): The database session.
        email (str): The email address to verify.

    Returns:
        models.User: The verified user object if found and verified, else None.
    """
    db_user = db.query(models.User).filter(models.User.email == email).first()
    if not db_user:
        return None

    if db_user.is_verified:
        return db_user

    db_user.is_verified = True
    db.commit()
    db.refresh(db_user)
    return db_user


def update_password(db: Session, user_id: int, new_hashed_password: str):
    """Update a user's password.

    Args:
        db (Session): The database session.
        user_id (int): The ID of the user.
        new_hashed_password (str): The new hashed password.

    Returns:
        models.User: The updated user object if found, else None.
    """
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if not db_user:
        return None
    db_user.hashed_password = new_hashed_password
    db.commit()
    db.refresh(db_user)
    return db_user
