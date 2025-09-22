from sqlalchemy.orm import Session
from sqlalchemy import or_, extract, and_
from datetime import date, timedelta
from app import models, schemas


def get_contact(db: Session, contact_id: int, user_id: int):
    """Retrieve a specific contact by ID for a given user.

    Args:
        db (Session): The database session.
        contact_id (int): The ID of the contact to retrieve.
        user_id (int): The ID of the owner user.

    Returns:
        models.Contact: The contact object if found, else None.
    """
    return (
        db.query(models.Contact)
        .filter(models.Contact.id == contact_id, models.Contact.owner_id == user_id)
        .first()
    )


def get_contacts(db: Session, user_id: int, skip: int = 0, limit: int = 100):
    """Retrieve a list of contacts for a given user with pagination.

    Args:
        db (Session): The database session.
        user_id (int): The ID of the owner user.
        skip (int, optional): Number of records to skip. Defaults to 0.
        limit (int, optional): Maximum number of records to return. Defaults to 100.

    Returns:
        List[models.Contact]: A list of contact objects.
    """
    return (
        db.query(models.Contact)
        .filter(models.Contact.owner_id == user_id)
        .offset(skip)
        .limit(limit)
        .all()
    )


def search_contacts(
    db: Session, user_id: int, query: str, skip: int = 0, limit: int = 100
):
    """Search for contacts by name or email for a given user with pagination.

    Args:
        db (Session): The database session.
        user_id (int): The ID of the owner user.
        query (str): The search query string.
        skip (int, optional): Number of records to skip. Defaults to 0.
        limit (int, optional): Maximum number of records to return. Defaults to 100.

    Returns:
        List[models.Contact]: A list of matching contact objects.
    """
    return (
        db.query(models.Contact)
        .filter(
            models.Contact.owner_id == user_id,
            or_(
                models.Contact.first_name.ilike(f"%{query}%"),
                models.Contact.last_name.ilike(f"%{query}%"),
                models.Contact.email.ilike(f"%{query}%"),
            ),
        )
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_upcoming_birthdays(db: Session, user_id: int):
    """Retrieve contacts with upcoming birthdays within the next 7 days for a given user.

    This function handles cases where the 7-day period spans across months or years.

    Args:
        db (Session): The database session.
        user_id (int): The ID of the owner user.

    Returns:
        List[models.Contact]: A list of contacts with upcoming birthdays.
    """
    today = date.today()
    next_week = today + timedelta(days=7)

    if today.year == next_week.year:
        return (
            db.query(models.Contact)
            .filter(
                models.Contact.owner_id == user_id,
                and_(
                    extract("month", models.Contact.birth_date) >= today.month,
                    extract("month", models.Contact.birth_date) <= next_week.month,
                    extract("day", models.Contact.birth_date) >= today.day,
                    extract("day", models.Contact.birth_date) <= next_week.day,
                ),
            )
            .all()
        )
    else:
        return (
            db.query(models.Contact)
            .filter(
                models.Contact.owner_id == user_id,
                or_(
                    and_(
                        extract("month", models.Contact.birth_date) == today.month,
                        extract("day", models.Contact.birth_date) >= today.day,
                    ),
                    and_(
                        extract("month", models.Contact.birth_date) == next_week.month,
                        extract("day", models.Contact.birth_date) <= next_week.day,
                    ),
                ),
            )
            .all()
        )


def create_contact(db: Session, contact: schemas.ContactCreate, user_id: int):
    """Create a new contact for a given user.

    Args:
        db (Session): The database session.
        contact (schemas.ContactCreate): The contact creation data.
        user_id (int): The ID of the owner user.

    Returns:
        models.Contact: The created contact object.
    """
    db_contact = models.Contact(**contact.model_dump(), owner_id=user_id)
    db.add(db_contact)
    db.commit()
    db.refresh(db_contact)
    return db_contact


def update_contact(
    db: Session, contact_id: int, contact: schemas.ContactUpdate, user_id: int
):
    """Update an existing contact for a given user.

    Args:
        db (Session): The database session.
        contact_id (int): The ID of the contact to update.
        contact (schemas.ContactUpdate): The contact update data.
        user_id (int): The ID of the owner user.

    Returns:
        models.Contact: The updated contact object if found, else None.
    """
    db_contact = (
        db.query(models.Contact)
        .filter(models.Contact.id == contact_id, models.Contact.owner_id == user_id)
        .first()
    )

    if db_contact:
        update_data = contact.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            if value is not None:  # Only update non-None fields
                setattr(db_contact, key, value)
        db.commit()
        db.refresh(db_contact)
    return db_contact


def delete_contact(db: Session, contact_id: int, user_id: int):
    """Delete a contact for a given user.

    Args:
        db (Session): The database session.
        contact_id (int): The ID of the contact to delete.
        user_id (int): The ID of the owner user.

    Returns:
        models.Contact: The deleted contact object if found, else None.
    """
    db_contact = (
        db.query(models.Contact)
        .filter(models.Contact.id == contact_id, models.Contact.owner_id == user_id)
        .first()
    )

    if db_contact:
        db.delete(db_contact)
        db.commit()
    return db_contact
