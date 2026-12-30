"""
How reliable a broker is, from 0 to 100, based on finished shipments between two brokers.

    50%  completion   delivered shipments, with the Bayesian correction (s + 2) / (n + 4)
    25%  response     hours from being asked to accepting
    25%  adherence    stars from the other broker

A new broker starts at the neutral 65. The score moves to the broker's own result
over the first five shipments.
"""

import statistics

from services import shipment_store

NEUTRAL = 65
ENOUGH_SHIPMENTS = 5
WEIGHTS = {"completion": 0.50, "response": 0.25, "adherence": 0.25}


def _response_score(hours: float) -> int:
    return 100 if hours < 4 else 75 if hours < 12 else 50 if hours < 24 else 25


def _failed(shipment: dict, broker_id: str) -> bool:
    """This broker broke an agreement or never answered.

    Saying no before an agreement is fair, so it does not count.
    """
    return (shipment["status"] == "cancelled" and shipment["cancelled_by"] == broker_id
            and bool(shipment["accepted_at"] or shipment["expired"]))


def score_of(broker_id: str, shipments: list[dict]) -> dict:
    """`shipments` may include those of other brokers."""
    shared = [item for item in shipments if item["receiver_id"] and broker_id in (item["sender_id"], item["receiver_id"])]
    delivered = sum(item["status"] == "delivered" for item in shared)
    finished = delivered + sum(_failed(item, broker_id) for item in shared)
    hours = [(item["accepted_at"] - item["created_at"]).total_seconds() / 3600
             for item in shared if item["receiver_id"] == broker_id and item["accepted_at"]]
    stars = [rating["stars"] for item in shared for rating in item["ratings"] if rating["rater_id"] != broker_id]

    parts = {
        "completion": (delivered + 2) / (finished + 4) * 100 if finished else NEUTRAL,
        "response": _response_score(statistics.mean(hours)) if hours else NEUTRAL,
        "adherence": statistics.mean(stars) / 5 * 100 if stars else NEUTRAL,
    }
    own = sum(parts[name] * weight for name, weight in WEIGHTS.items())
    share = min(1, finished / ENOUGH_SHIPMENTS)
    return {
        "score": round(NEUTRAL * (1 - share) + own * share, 1),
        "is_new": finished < ENOUGH_SHIPMENTS,
        "finished": finished, "delivered": delivered,
        "average_hours_to_accept": round(statistics.mean(hours), 1) if hours else None,
        "average_stars": round(statistics.mean(stars), 1) if stars else None, "ratings": len(stars),
        "parts": {name: round(value, 1) for name, value in parts.items()},
    }


async def scores_of(broker_ids: list[str]) -> dict[str, dict]:
    shipments = await shipment_store.of_brokers(broker_ids) if broker_ids else []
    return {broker_id: score_of(broker_id, shipments) for broker_id in broker_ids}
