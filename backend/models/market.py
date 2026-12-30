from enum import Enum
from typing import Annotated, Literal, Optional

from pydantic import BaseModel, BeforeValidator, Field, StringConstraints

from models.user import OptionalPhone, _blank_to_none


class ListingStatus(str, Enum):
    available = "available"
    reserved = "reserved"    # the farmer accepted a broker
    sold = "sold"
    withdrawn = "withdrawn"  # removed by the farmer


Positive = Annotated[float, Field(gt=0, le=1_000_000_000, allow_inf_nan=False)]
OptionalPositive = Annotated[Optional[Positive], BeforeValidator(_blank_to_none)]
Percent = Annotated[Optional[Annotated[float, Field(ge=0, le=100, allow_inf_nan=False)]], BeforeValidator(_blank_to_none)]


def _short_text(length: int):
    text = Annotated[str, StringConstraints(strip_whitespace=True, max_length=length)]
    return Annotated[Optional[text], BeforeValidator(_blank_to_none)]


class ListingInput(BaseModel):
    """What a farmer fills in. The owner always comes from the login."""

    location: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    crop_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
    quantity: Positive
    unit: Literal["kg", "quintal", "tonne", "bag", "crate"] = "kg"
    kg_per_container: OptionalPositive = None
    price: Positive
    price_unit: Literal["kg", "quintal"] = "kg"
    # Stated by the farmer, not checked by anyone
    variety: _short_text(60) = None
    quality: Annotated[Optional[Literal["good", "average", "mixed"]], BeforeValidator(_blank_to_none)] = None
    moisture_percent: Percent = None
    contact: OptionalPhone = None


class ListingAction(str, Enum):
    sold = "sold"
    withdraw = "withdraw"
    relist = "relist"      # also renews a listing that is still open
    release = "release"    # the deal with the accepted broker fell through


class InterestInput(BaseModel):
    offer_price_per_kg: OptionalPositive = None
    message: _short_text(300) = None


class InterestDecision(str, Enum):
    accept = "accept"
    reject = "reject"
