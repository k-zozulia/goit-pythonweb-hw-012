from fastapi.testclient import TestClient
from datetime import date, timedelta
from app.models import Contact


def test_create_contact(client: TestClient, user_token, user, db):
    """Test creating a new contact via POST /contacts/"""
    headers = {"Authorization": f"Bearer {user_token}"}
    contact_data = {
        "first_name": "Jane",
        "last_name": "Smith",
        "email": "jane@example.com",
        "phone_number": "0987654321",
        "birth_date": "1995-05-10",
        "additional_data": "Test contact",
    }

    response = client.post("/contacts/", json=contact_data, headers=headers)

    assert response.status_code == 201
    data = response.json()
    assert data["first_name"] == "Jane"
    assert data["last_name"] == "Smith"
    assert data["email"] == "jane@example.com"
    assert data["owner_id"] == user.id


def test_create_contact_unauthenticated(client: TestClient):
    """Test creating a contact without authentication"""
    contact_data = {
        "first_name": "Jane",
        "last_name": "Smith",
        "email": "jane@example.com",
        "phone_number": "0987654321",
        "birth_date": "1995-05-10",
    }

    response = client.post("/contacts/", json=contact_data)

    assert response.status_code == 403
    assert "Not authenticated" in response.json()["detail"]


def test_read_contacts(client: TestClient, user_token, contact, user):
    """Test retrieving contacts via GET /contacts/"""
    headers = {"Authorization": f"Bearer {user_token}"}
    response = client.get("/contacts/", headers=headers)

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == contact.id
    assert data[0]["first_name"] == contact.first_name


def test_read_contacts_with_search(client: TestClient, user_token, contact, user):
    """Test retrieving contacts with search query via GET /contacts/?search=..."""
    headers = {"Authorization": f"Bearer {user_token}"}
    response = client.get("/contacts/?search=John", headers=headers)

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["first_name"] == "John"

    response = client.get("/contacts/?search=nonexistent", headers=headers)
    assert response.status_code == 200
    assert len(response.json()) == 0


def test_read_contacts_unauthenticated(client: TestClient):
    """Test retrieving contacts without authentication"""
    response = client.get("/contacts/")

    assert response.status_code == 403
    assert "Not authenticated" in response.json()["detail"]


def test_get_upcoming_birthdays(client: TestClient, user_token, user, db):
    """Test retrieving upcoming birthdays via GET /contacts/upcoming-birthdays"""
    headers = {"Authorization": f"Bearer {user_token}"}
    today = date.today()

    upcoming_contact = Contact(
        first_name="Upcoming",
        last_name="Birthday",
        email="upcoming@example.com",
        phone_number="123",
        birth_date=today + timedelta(days=3),
        owner_id=user.id,
    )
    db.add(upcoming_contact)
    db.commit()

    response = client.get("/contacts/upcoming-birthdays", headers=headers)

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["first_name"] == "Upcoming"


def test_get_upcoming_birthdays_unauthenticated(client: TestClient):
    """Test retrieving upcoming birthdays without authentication"""
    response = client.get("/contacts/upcoming-birthdays")

    assert response.status_code == 403
    assert "Not authenticated" in response.json()["detail"]


def test_read_contact(client: TestClient, user_token, contact):
    """Test retrieving a specific contact via GET /contacts/{contact_id}"""
    headers = {"Authorization": f"Bearer {user_token}"}
    response = client.get(f"/contacts/{contact.id}", headers=headers)

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == contact.id
    assert data["first_name"] == contact.first_name


def test_read_contact_not_found(client: TestClient, user_token):
    """Test retrieving non-existent contact"""
    headers = {"Authorization": f"Bearer {user_token}"}
    response = client.get("/contacts/999", headers=headers)

    assert response.status_code == 404
    assert "Contact not found" in response.json()["detail"]


def test_read_contact_unauthenticated(client: TestClient, contact):
    """Test retrieving a specific contact without authentication"""
    response = client.get(f"/contacts/{contact.id}")

    assert response.status_code == 403
    assert "Not authenticated" in response.json()["detail"]


def test_update_contact(client: TestClient, user_token, contact):
    """Test updating a contact via PUT /contacts/{contact_id}"""
    headers = {"Authorization": f"Bearer {user_token}"}
    update_data = {
        "first_name": "Updated",
        "last_name": contact.last_name,
        "email": contact.email,
        "phone_number": contact.phone_number,
        "birth_date": str(contact.birth_date),
        "additional_data": "Updated data",
    }

    response = client.put(f"/contacts/{contact.id}", json=update_data, headers=headers)

    assert response.status_code == 200
    data = response.json()
    assert data["first_name"] == "Updated"
    assert data["additional_data"] == "Updated data"


def test_update_contact_not_found(client: TestClient, user_token):
    """Test updating non-existent contact"""
    headers = {"Authorization": f"Bearer {user_token}"}
    update_data = {"first_name": "Updated"}

    response = client.put("/contacts/999", json=update_data, headers=headers)

    assert response.status_code == 404
    assert "Contact not found" in response.json()["detail"]


def test_update_contact_unauthenticated(client: TestClient, contact):
    """Test updating a contact without authentication"""
    update_data = {"first_name": "Updated"}

    response = client.put(f"/contacts/{contact.id}", json=update_data)

    assert response.status_code == 403
    assert "Not authenticated" in response.json()["detail"]


def test_delete_contact(client: TestClient, user_token, contact):
    """Test deleting a contact via DELETE /contacts/{contact_id}"""
    headers = {"Authorization": f"Bearer {user_token}"}
    response = client.delete(f"/contacts/{contact.id}", headers=headers)

    assert response.status_code == 200
    assert "Contact deleted successfully" in response.json()["message"]

    response = client.get(f"/contacts/{contact.id}", headers=headers)
    assert response.status_code == 404


def test_delete_contact_not_found(client: TestClient, user_token):
    """Test deleting non-existent contact"""
    headers = {"Authorization": f"Bearer {user_token}"}
    response = client.delete("/contacts/999", headers=headers)

    assert response.status_code == 404
    assert "Contact not found" in response.json()["detail"]


def test_delete_contact_unauthenticated(client: TestClient, contact):
    """Test deleting a contact without authentication"""
    response = client.delete(f"/contacts/{contact.id}")

    assert response.status_code == 403
    assert "Not authenticated" in response.json()["detail"]
