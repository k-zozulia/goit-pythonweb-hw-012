from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List, Optional

from app import schemas
from app.database import get_db
from app.auth_service import get_current_user
from app.crud import contacts as contact_crud

router = APIRouter(prefix="/contacts", tags=["contacts"])


@router.post("/", response_model=schemas.Contact, status_code=status.HTTP_201_CREATED)
def create_contact(
    contact: schemas.ContactCreate,
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_user),
):
    """Create a new contact for the current user.

    Args:
        contact (schemas.ContactCreate): The contact creation data.
        db (Session, optional): The database session.
        current_user (schemas.UserResponse, optional): The current user.

    Returns:
        schemas.Contact: The created contact.
    """
    return contact_crud.create_contact(db=db, contact=contact, user_id=current_user.id)


@router.get("/", response_model=List[schemas.Contact])
def read_contacts(
    skip: int = 0,
    limit: int = 100,
    search: Optional[str] = Query(None, description="Search by name, surname or email"),
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_user),
):
    """Read contacts for the current user, with optional search and pagination.

    Args:
        skip (int, optional): Number of records to skip. Defaults to 0.
        limit (int, optional): Maximum records to return. Defaults to 100.
        search (Optional[str], optional): Search query.
        db (Session, optional): The database session.
        current_user (schemas.UserResponse, optional): The current user.

    Returns:
        List[schemas.Contact]: List of contacts.
    """
    if search:
        return contact_crud.search_contacts(
            db, user_id=current_user.id, query=search, skip=skip, limit=limit
        )
    return contact_crud.get_contacts(
        db, user_id=current_user.id, skip=skip, limit=limit
    )


@router.get("/upcoming-birthdays", response_model=List[schemas.Contact])
def get_upcoming_birthdays(
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_user),
):
    """Get contacts with upcoming birthdays for the current user.

    Args:
        db (Session, optional): The database session.
        current_user (schemas.UserResponse, optional): The current user.

    Returns:
        List[schemas.Contact]: List of contacts with upcoming birthdays.
    """
    return contact_crud.get_upcoming_birthdays(db, user_id=current_user.id)


@router.get("/{contact_id}", response_model=schemas.Contact)
def read_contact(
    contact_id: int,
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_user),
):
    """Read a specific contact by ID for the current user.

    Args:
        contact_id (int): The contact ID.
        db (Session, optional): The database session.
        current_user (schemas.UserResponse, optional): The current user.

    Returns:
        schemas.Contact: The contact.

    Raises:
        HTTPException: If contact not found.
    """
    db_contact = contact_crud.get_contact(
        db, contact_id=contact_id, user_id=current_user.id
    )
    if db_contact is None:
        raise HTTPException(status_code=404, detail="Contact not found")
    return db_contact


@router.put("/{contact_id}", response_model=schemas.Contact)
def update_contact(
    contact_id: int,
    contact: schemas.ContactUpdate,
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_user),
):
    """Update a contact by ID for the current user.

    Args:
        contact_id (int): The contact ID.
        contact (schemas.ContactUpdate): The update data.
        db (Session, optional): The database session.
        current_user (schemas.UserResponse, optional): The current user.

    Returns:
        schemas.Contact: The updated contact.

    Raises:
        HTTPException: If contact not found.
    """
    db_contact = contact_crud.update_contact(
        db, contact_id=contact_id, contact=contact, user_id=current_user.id
    )
    if db_contact is None:
        raise HTTPException(status_code=404, detail="Contact not found")
    return db_contact


@router.delete("/{contact_id}")
def delete_contact(
    contact_id: int,
    db: Session = Depends(get_db),
    current_user: schemas.UserResponse = Depends(get_current_user),
):
    """Delete a contact by ID for the current user.

    Args:
        contact_id (int): The contact ID.
        db (Session, optional): The database session.
        current_user (schemas.UserResponse, optional): The current user.

    Returns:
        dict: Deletion message.

    Raises:
        HTTPException: If contact not found.
    """
    db_contact = contact_crud.delete_contact(
        db, contact_id=contact_id, user_id=current_user.id
    )
    if db_contact is None:
        raise HTTPException(status_code=404, detail="Contact not found")
    return {"message": "Contact deleted successfully"}
