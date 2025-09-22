from datetime import date, timedelta
from sqlalchemy.orm import Session
from app.crud.contacts import (
    get_contact,
    get_contacts,
    search_contacts,
    get_upcoming_birthdays,
    create_contact,
    update_contact,
    delete_contact,
)
from app.schemas import ContactCreate, ContactUpdate
from app.models import Contact


def test_get_contact(db: Session, contact, user):
    """Test retrieving a specific contact by ID"""
    result = get_contact(db, contact.id, user.id)
    assert result.id == contact.id
    assert result.first_name == "John"


def test_get_contact_not_found(db: Session, user):
    """Test retrieving non-existent contact"""
    result = get_contact(db, 999, user.id)
    assert result is None


def test_get_contacts(db: Session, contact, user):
    """Test retrieving all contacts for a user"""
    results = get_contacts(db, user.id)
    assert len(results) == 1
    assert results[0].id == contact.id


def test_search_contacts(db: Session, contact, user):
    """Test searching contacts by name or email"""
    # Search by first name
    results = search_contacts(db, user.id, "John")
    assert len(results) == 1
    assert results[0].first_name == "John"

    results = search_contacts(db, user.id, "nonexistent")
    assert len(results) == 0


def test_get_upcoming_birthdays(db: Session, user):
    """Test retrieving contacts with upcoming birthdays"""
    today = date.today()

    upcoming_contact = Contact(
        first_name="Upcoming",
        last_name="Birthday",
        email="upcoming@example.com",
        phone_number="123",
        birth_date=today + timedelta(days=3),
        owner_id=user.id,
    )

    past_contact = Contact(
        first_name="Past",
        last_name="Birthday",
        email="past@example.com",
        phone_number="456",
        birth_date=today - timedelta(days=1),
        owner_id=user.id,
    )

    db.add_all([upcoming_contact, past_contact])
    db.commit()

    results = get_upcoming_birthdays(db, user.id)
    assert len(results) == 1
    assert results[0].first_name == "Upcoming"


def test_create_contact(db: Session, user):
    """Test creating a new contact"""
    contact_data = ContactCreate(
        first_name="New",
        last_name="Contact",
        email="new@example.com",
        phone_number="789",
        birth_date=date(2000, 1, 1),
    )
    result = create_contact(db, contact_data, user.id)
    assert result.first_name == "New"
    assert result.owner_id == user.id
    assert result.email == "new@example.com"


def test_update_contact(db: Session, contact, user):
    """Test updating an existing contact"""
    update_data = ContactUpdate(
        first_name="Updated",
        last_name=contact.last_name,
        email=contact.email,
        phone_number=contact.phone_number,
        birth_date=contact.birth_date,
    )
    result = update_contact(db, contact.id, update_data, user.id)
    assert result.first_name == "Updated"
    assert result.id == contact.id


def test_update_contact_not_found(db: Session, user):
    """Test updating non-existent contact"""
    update_data = ContactUpdate(first_name="Updated Name")
    result = update_contact(db, 999, update_data, user.id)
    assert result is None


def test_delete_contact(db: Session, contact, user):
    """Test deleting an existing contact"""
    result = delete_contact(db, contact.id, user.id)
    assert result.id == contact.id

    remaining = get_contact(db, contact.id, user.id)
    assert remaining is None


def test_delete_contact_not_found(db: Session, user):
    """Test deleting non-existent contact"""
    result = delete_contact(db, 999, user.id)
    assert result is None
