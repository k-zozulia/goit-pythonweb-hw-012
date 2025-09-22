from pydantic import BaseModel, EmailStr, ConfigDict
from datetime import date
from typing import Optional


class UserBase(BaseModel):
    """Base user schema.

    Attributes:
        email (EmailStr): User's email.
        username (str): User's username.
        role (str): User's role.
    """

    email: EmailStr
    username: str
    role: str


class UserCreate(UserBase):
    """User creation schema.

    Attributes:
        password (str): User's password.
        role (str): User's role.
    """

    password: str
    role: str


class UserLogin(BaseModel):
    """User login schema.

    Attributes:
        email (EmailStr): User's email.
        password (str): User's password.
    """

    email: EmailStr
    password: str


class UserResponse(UserBase):
    """User response schema.

    Attributes:
        id (int): User ID.
        is_verified (bool): Verification status.
        avatar (Optional[str]): Avatar URL.
        role (str): User's role.
    """

    id: int
    is_verified: bool
    avatar: Optional[str] = None
    role: str

    model_config = ConfigDict(from_attributes=True)


class UserUpdate(BaseModel):
    """User update schema.

    Attributes:
        username (Optional[str]): New username.
        avatar (Optional[str]): New avatar URL.
        role (Optional[str]): New role.
    """

    username: Optional[str] = None
    avatar: Optional[str] = None
    role: Optional[str] = None


class RequestEmail(BaseModel):
    """Email request schema.

    Attributes:
        email (EmailStr): Email address.
    """

    email: EmailStr


class ResetPassword(BaseModel):
    """Password reset schema.

    Attributes:
        token (str): The reset token from email.
        new_password (str): The new password.
    """

    token: str
    new_password: str


class Token(BaseModel):
    """Token schema.

    Attributes:
        access_token (str): Access token.
        token_type (str): Token type.
    """

    access_token: str
    token_type: str


class TokenData(BaseModel):
    """Token data schema.

    Attributes:
        email (Optional[str]): Email from token.
    """

    email: Optional[str] = None


class ContactBase(BaseModel):
    """Base contact schema.

    Attributes:
        first_name (str): First name.
        last_name (str): Last name.
        email (EmailStr): Email.
        phone_number (str): Phone number.
        birth_date (date): Birth date.
        additional_data (Optional[str]): Additional data.
    """

    first_name: str
    last_name: str
    email: EmailStr
    phone_number: str
    birth_date: date
    additional_data: Optional[str] = None


class ContactCreate(ContactBase):
    """Contact creation schema."""

    pass


class ContactUpdate(ContactBase):
    """Contact update schema."""

    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone_number: Optional[str] = None
    birth_date: Optional[date] = None
    additional_data: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class Contact(ContactBase):
    """Contact response schema.

    Attributes:
        id (int): Contact ID.
        owner_id (int): Owner user ID.
    """

    id: int
    owner_id: int

    model_config = ConfigDict(from_attributes=True)
