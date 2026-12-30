from enum import Enum
from typing import Annotated, Optional

from pydantic import (
    AfterValidator, BaseModel, BeforeValidator, ConfigDict, EmailStr, Field, StringConstraints,
)

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_BYTES = 72  # bcrypt ignores everything after this


class UserRole(str, Enum):
    farmer = "farmer"
    broker = "broker"


def _check_password(password: str) -> str:
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must have at least {MIN_PASSWORD_LENGTH} characters")
    if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise ValueError(f"Password must be at most {MAX_PASSWORD_BYTES} bytes long")
    return password


def _check_location(location: str) -> str:
    if not any(character.isalpha() for character in location):
        raise ValueError("Location must be the name of a place")
    return location


def _blank_to_none(value):
    """Forms send an empty string for a field the user left blank."""
    return None if isinstance(value, str) and not value.strip() else value


def _lowercase(email: str) -> str:
    return email.strip().lower()


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Phone = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^\+?[0-9][0-9 \-]{6,19}$")]
Location = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100), AfterValidator(_check_location)
]
OptionalPhone = Annotated[Optional[Phone], BeforeValidator(_blank_to_none)]
OptionalLocation = Annotated[Optional[Location], BeforeValidator(_blank_to_none)]
Kilograms = Annotated[float, Field(ge=0, le=1_000_000_000, allow_inf_nan=False)]


class StorageCapacity(BaseModel):
    cold_storage_kg: Kilograms = 0.0
    dry_storage_kg: Kilograms = 0.0
    open_yard_kg: Kilograms = 0.0


class UserRegister(BaseModel):
    full_name: Name
    email: Annotated[EmailStr, AfterValidator(_lowercase)]
    password: Annotated[str, AfterValidator(_check_password)]
    role: UserRole
    phone: OptionalPhone = None
    location: OptionalLocation = None
    storage_capacity: Optional[StorageCapacity] = None


class UserLogin(BaseModel):
    # No format rules here, so accounts made before the rules existed still work.
    email: Annotated[str, StringConstraints(max_length=320), AfterValidator(_lowercase)]
    password: Annotated[str, StringConstraints(max_length=1000)]


class ProfileUpdate(BaseModel):
    """Only the fields that are sent are changed. Role and email are fixed."""

    model_config = ConfigDict(extra="forbid")

    full_name: Optional[Name] = None
    phone: OptionalPhone = None
    location: OptionalLocation = None
    storage_capacity: Optional[StorageCapacity] = None


class UserResponse(BaseModel):
    """What the API returns about a user. It must never include the password."""

    user_id: str
    full_name: str
    email: str
    role: UserRole
    phone: Optional[str] = None
    location: Optional[str] = None
    storage_capacity: Optional[StorageCapacity] = None


class LoginResponse(UserResponse):
    access_token: str
    token_type: str = "bearer"
