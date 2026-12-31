from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.concurrency import run_in_threadpool

from config.security import create_access_token, hash_password, verify_password
from config.settings import settings
from middleware.auth_middleware import get_current_user
from models.user import (
    LoginResponse, ProfileUpdate, StorageCapacity, UserLogin, UserRegister, UserResponse, UserRole,
)
from services import login_limiter, user_store

router = APIRouter(prefix="/auth", tags=["Authentication"])

FARMER_STORAGE_ERROR = HTTPException(
    status_code=status.HTTP_400_BAD_REQUEST,
    detail="Only brokers have storage capacity",
)


def address_of(request: Request) -> str:
    # Behind a hosting service, request.client is the service. It names the visitor in a header.
    visitor = request.headers.get(settings.client_ip_header, "") if settings.client_ip_header else ""
    if visitor:
        return visitor
    return request.client.host if request.client else ""


def refuse_if_too_many(limiter: login_limiter.Limiter, key, message: str) -> None:
    wait = limiter.seconds_until_allowed(key)
    if wait:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=message,
            headers={"Retry-After": str(wait)},
        )
    limiter.record_attempt(key)


def storage_record(storage: StorageCapacity) -> dict:
    return {**storage.model_dump(), "last_updated": datetime.now(timezone.utc)}


def public_profile(user: dict) -> dict:
    """The user's record without the password."""
    return {
        "user_id": str(user["_id"]),
        "full_name": user["full_name"],
        "email": user["email"],
        "role": user["role"],
        "phone": user.get("phone"),
        "location": user.get("location"),
        "storage_capacity": user.get("storage_capacity"),
    }


@router.post("/register")
async def register(user: UserRegister, request: Request):
    refuse_if_too_many(
        login_limiter.registrations, address_of(request),
        "Too many new accounts from this connection. Please try again in an hour.",
    )
    return await create_account(user)


async def create_account(user: UserRegister) -> dict:
    """Without the limit, so the demo data can use it too."""
    if user.storage_capacity and user.role is not UserRole.broker:
        raise FARMER_STORAGE_ERROR

    record = {
        "full_name": user.full_name,
        "email": user.email,
        # bcrypt is slow on purpose, so keep it off the main thread
        "password": await run_in_threadpool(hash_password, user.password),
        "role": user.role.value,
        "phone": user.phone,
        "location": user.location,
        "created_at": datetime.now(timezone.utc),
    }
    # Without a storage record a broker counts as "unknown", not as having none.
    if user.storage_capacity:
        record["storage_capacity"] = storage_record(user.storage_capacity)

    try:
        user_id = await user_store.insert(record)
    except user_store.EmailAlreadyUsed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        ) from None

    return {"message": "User registered successfully", "id": user_id, "role": user.role.value}


@router.post("/login", response_model=LoginResponse)
async def login(credentials: UserLogin, request: Request):
    limit_key = (address_of(request), credentials.email)
    refuse_if_too_many(login_limiter.logins, limit_key, "Too many failed logins. Please try again in 15 minutes.")

    user = await user_store.find_by_email(credentials.email)
    password_ok = await run_in_threadpool(
        verify_password, credentials.password, user["password"] if user else None
    )
    if not password_ok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    login_limiter.logins.clear(limit_key)
    return {**public_profile(user), "access_token": create_access_token(str(user["_id"]))}


@router.get("/me", response_model=UserResponse)
async def get_my_profile(user: dict = Depends(get_current_user)):
    return public_profile(user)


@router.patch("/me", response_model=UserResponse)
async def update_my_profile(update: ProfileUpdate, user: dict = Depends(get_current_user)):
    changes = update.model_dump(exclude_unset=True, exclude={"storage_capacity"})
    if changes.get("full_name", "") is None:
        del changes["full_name"]  # a name can be changed but not removed

    if update.storage_capacity:
        if user["role"] != UserRole.broker.value:
            raise FARMER_STORAGE_ERROR
        changes["storage_capacity"] = storage_record(update.storage_capacity)

    if not changes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields to update",
        )

    updated = await user_store.update(str(user["_id"]), changes)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return public_profile(updated)
