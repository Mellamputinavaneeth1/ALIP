import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import AwareDatetime

from middleware.auth_middleware import get_current_user
from services import notification_service

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("")
async def my_notifications(
    unread_only: bool = False,
    page: int = Query(1, ge=1, le=100_000),
    page_size: int = Query(20, ge=1, le=50),
    user: dict = Depends(get_current_user),
):
    """Your own notifications, newest first."""
    return await notification_service.page_for(user, unread_only, page, page_size)


@router.get("/unread")
async def unread_count(user: dict = Depends(get_current_user)):
    return await notification_service.unread_for(user)


@router.post("/{notification_id}/read")
async def mark_as_read(notification_id: str, user: dict = Depends(get_current_user)):
    if not await notification_service.inbox_of(user).mark_read(notification_id):
        raise HTTPException(status_code=404, detail="This notification was not found.")
    return {"success": True}


@router.post("/read-all")
async def mark_all_as_read(
    up_to: AwareDatetime = Query(description="created_at of the newest notification on the screen"),
    user: dict = Depends(get_current_user),
):
    await notification_service.inbox_of(user).mark_all_read(up_to.astimezone(datetime.timezone.utc))
    return {"success": True}
