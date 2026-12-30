from enum import Enum
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from models.market import OptionalPositive, Positive, _short_text


class ShipmentInput(BaseModel):
    """The sender comes from the login. Crop, source and distance come from the listing."""

    listing_id: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    destination_region: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    quantity_kg: Positive
    truck_type: Literal["small", "medium", "large"] = "medium"
    receiver_id: _short_text(100) = None
    price_per_kg: OptionalPositive = None     # asked from the receiving broker
    notes: _short_text(300) = None


class ShipmentAction(str, Enum):
    accept = "accept"     # the receiving broker agrees
    send = "send"         # the truck has left
    deliver = "deliver"   # the crop has arrived
    cancel = "cancel"


class RatingInput(BaseModel):
    stars: int = Field(ge=1, le=5)
    comment: _short_text(300) = None
