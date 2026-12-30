"""Shipments between brokers. Only brokers can use these."""

from fastapi import APIRouter, Depends

from middleware.auth_middleware import require_broker
from models.shipment import RatingInput, ShipmentAction, ShipmentInput
from routes.market import answer
from services import shipment_service

router = APIRouter(prefix="/market/shipments", tags=["Shipments"])


@router.get("")
async def my_shipments(broker: dict = Depends(require_broker)):
    """Sent and received, newest first, with this broker's own reliability score."""
    return {"success": True, **await shipment_service.mine(broker)}


@router.get("/stock")
async def my_stock(broker: dict = Depends(require_broker)):
    """Crops bought from farmers that can still be sent."""
    return {"success": True, "stock": await shipment_service.stock(broker)}


@router.post("")
async def create_shipment(data: ShipmentInput, broker: dict = Depends(require_broker)):
    return {"success": True, "shipment": await answer(shipment_service.create(data, broker))}


@router.post("/{shipment_id}/rating")
async def rate_other_broker(shipment_id: str, data: RatingInput, broker: dict = Depends(require_broker)):
    return {"success": True, "shipment": await answer(shipment_service.rate(shipment_id, data, broker))}


@router.post("/{shipment_id}/{action}")
async def change_shipment(shipment_id: str, action: ShipmentAction, broker: dict = Depends(require_broker)):
    return {"success": True, "shipment": await answer(shipment_service.act(shipment_id, action, broker))}
