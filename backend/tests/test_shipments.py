"""Module 7: shipments between brokers, stock and ratings."""

import asyncio
import datetime

import pytest

from config.clock import utc_now
from config.settings import load_settings
from services import listing_store, notification_store, shipment_service, shipment_store


@pytest.fixture(autouse=True)
def empty_stores():
    for store in (listing_store, notification_store, shipment_store):
        store.STORE_PATH.unlink(missing_ok=True)


@pytest.fixture
def call(client):
    def send(user, path, body=None, status=200, method="POST"):
        reply = client.request(method, path, json=body, headers=user["headers"])
        assert reply.status_code == status, reply.text
        return reply.json()
    return send


@pytest.fixture
def people(new_user):
    """A farmer in Guntur, the sending broker there and a receiving broker in Vijayawada."""
    return (new_user("farmer", full_name="Lakshmi", location="Guntur"),
            new_user("broker", full_name="Arjun", location="Guntur", phone="9000000001"),
            new_user("broker", full_name="Meena", location="Vijayawada", phone="9000000002"))


@pytest.fixture
def bought(call, people):
    """5,000 kg of tomatoes that the farmer sold to Arjun."""
    farmer, sender, _ = people
    listing = call(farmer, "/market/listing/add",
                   {"location": "Guntur", "crop_name": "tomato", "quantity": 5000, "price": 10})["listing"]["id"]
    call(sender, f"/market/listings/{listing}/interest", {})
    call(farmer, f"/market/listing/{listing}/interest/{sender['user_id']}/accept")
    return listing


@pytest.fixture
def ship(call, people, bought):
    def create(status=200, **changes):
        body = {"listing_id": bought, "destination_region": "Vijayawada", "quantity_kg": 2000,
                "receiver_id": people[2]["user_id"], **changes}
        reply = call(people[1], "/market/shipments", body, status)
        return reply["shipment"] if status == 200 else reply["detail"]
    return create


@pytest.fixture
def step(call):
    return lambda user, shipment, action, status=200: call(user, f"/market/shipments/{shipment['id']}/{action}", status=status)


def shipments(call, user):
    return call(user, "/market/shipments", method="GET")


def left(call, user):
    return [item["remaining_kg"] for item in call(user, "/market/shipments/stock", method="GET")["stock"]]


def titles(call, user):
    return [note["title"] for note in call(user, "/notifications", method="GET")["notifications"] if note["kind"] == "shipment"]


# --- The whole way ----------------------------------------------------------

def test_from_listing_to_rating(call, people, ship, step):
    _, sender, receiver = people
    shipment = ship(price_per_kg=14)
    assert shipment["status"] == "pending" and shipment["actions"] == ["cancel"]
    assert shipment["partner"] == {"name": "Meena", "phone": None}
    assert left(call, sender) == [3000]

    seen, = shipments(call, receiver)["shipments"]
    assert seen["role"] == "receiver" and seen["actions"] == ["accept", "cancel"] and seen["price_per_kg"] == 14
    step(receiver, shipment, "accept")
    seen, = shipments(call, sender)["shipments"]
    assert seen["partner"]["phone"] == "9000000002" and seen["actions"] == ["send", "cancel"]
    step(sender, shipment, "send")
    done = step(receiver, shipment, "deliver")["shipment"]
    assert done["status"] == "delivered" and done["can_rate"] and done["actions"] == []
    assert done["created_at"] <= done["accepted_at"] <= done["sent_at"] <= done["delivered_at"]

    call(sender, f"/market/shipments/{shipment['id']}/rating", {"stars": 5, "comment": "Quick"})
    result = shipments(call, receiver)["reliability"]
    assert (result["average_stars"], result["finished"]) == (5, 1) and result["score"] > 65
    assert titles(call, sender) == ["Shipment delivered", "Shipment accepted"]
    assert titles(call, receiver) == ["You received a rating", "Shipment on its way", "A broker wants to send you a crop"]


def test_without_a_receiving_broker(call, people, ship, step):
    sender = people[1]
    shipment = ship(receiver_id="")
    assert shipment["partner"] is None and shipment["actions"] == ["send", "cancel"]
    step(sender, shipment, "send")
    done = step(sender, shipment, "deliver")["shipment"]
    assert done["status"] == "delivered" and not done["can_rate"]
    call(sender, f"/market/shipments/{shipment['id']}/rating", {"stars": 5}, 409)
    assert shipments(call, sender)["reliability"]["score"] == 65


# --- Allowed steps ----------------------------------------------------------

def test_steps_cannot_be_skipped_or_reversed(people, ship, step):
    _, sender, receiver = people
    shipment = ship()
    step(sender, shipment, "send", 409)      # not accepted yet
    step(sender, shipment, "accept", 409)    # not the receiver
    step(sender, shipment, "deliver", 409)
    step(receiver, shipment, "accept")
    step(receiver, shipment, "accept", 409)
    step(receiver, shipment, "send", 409)
    step(sender, shipment, "send")
    step(sender, shipment, "deliver", 409)   # the receiver confirms it
    step(receiver, shipment, "cancel", 409)  # already on the road
    step(receiver, shipment, "deliver")
    for user in (sender, receiver):
        for action in ("accept", "send", "deliver", "cancel"):
            step(user, shipment, action, 409)


def test_other_people_cannot_reach_a_shipment(call, people, ship, step, new_user):
    shipment, stranger = ship(), new_user("broker")
    step(stranger, shipment, "accept", 404)
    call(stranger, f"/market/shipments/{shipment['id']}/rating", {"stars": 1}, 404)
    assert shipments(call, stranger)["shipments"] == []
    step(people[1], {"id": "unknown"}, "cancel", 404)


# --- Stock ------------------------------------------------------------------

@pytest.mark.parametrize("who, before", [("sender", []), ("receiver", []), ("sender", ["accept", "send"])])
def test_cancelling_returns_the_stock(call, people, ship, step, who, before):
    _, sender, receiver = people
    shipment = ship()
    for action in before:
        step(receiver if action == "accept" else sender, shipment, action)
    result = step(sender if who == "sender" else receiver, shipment, "cancel")["shipment"]
    assert result["status"] == "cancelled" and result["cancelled_by_me"] and left(call, sender) == [5000]


def test_only_the_bought_quantity_can_be_sent(call, people, ship):
    ship(quantity_kg=4000)
    assert "Only 1,000 kg" in ship(400, quantity_kg=1001)
    ship(quantity_kg=1000)
    assert left(call, people[1]) == []


def test_failed_saving_returns_the_stock(call, people, bought, ship, monkeypatch):
    from pymongo.errors import ConnectionFailure

    async def broken(shipment):
        raise ConnectionFailure("down")
    with monkeypatch.context() as patch:
        patch.setattr(shipment_store, "insert", broken)
        ship(503)
    assert left(call, people[1]) == [5000]


def test_the_deal_stays_while_a_shipment_exists(call, people, bought, ship, step):
    farmer, sender, _ = people
    shipment = ship()
    call(farmer, f"/market/listing/{bought}/status/release", status=409)
    call(sender, f"/market/listings/{bought}/interest/withdraw", status=409)
    step(sender, shipment, "cancel")
    call(farmer, f"/market/listing/{bought}/status/release")


def test_sold_listings_can_still_be_sent(call, people, bought, ship):
    call(people[0], f"/market/listing/{bought}/status/sold")
    ship()


# --- Wrong input ------------------------------------------------------------

@pytest.mark.parametrize("changes, part", [
    ({"destination_region": "Guntur", "receiver_id": None}, "already in this region"),
    ({"destination_region": "Delhi", "receiver_id": None}, "The limit is 500 km"),
    ({"destination_region": "Atlantis"}, "not a supported region"),
    ({"destination_region": "Hyderabad"}, "not registered in Hyderabad"),
    ({"receiver_id": "nobody"}, "not registered in Vijayawada")])
def test_refused_shipments(call, people, ship, changes, part):
    assert part in ship(400, **changes)
    assert left(call, people[1]) == [5000]


def test_you_cannot_send_to_yourself(people, ship):
    assert "your own shipment" in ship(400, receiver_id=people[1]["user_id"])


def test_only_the_buyer_can_send_a_crop(call, people, bought):
    body = {"listing_id": bought, "destination_region": "Hyderabad", "quantity_kg": 10}
    call(people[2], "/market/shipments", body, 404)


@pytest.mark.parametrize("quantity", [0, -5, None])
def test_quantity_must_be_positive(ship, quantity):
    ship(422, quantity_kg=quantity)


# --- Ratings ----------------------------------------------------------------

def test_one_rating_per_person_and_only_after_delivery(call, people, ship, step):
    _, sender, receiver = people
    shipment = ship()
    path = f"/market/shipments/{shipment['id']}/rating"
    call(sender, path, {"stars": 5}, 409)
    step(receiver, shipment, "accept"), step(sender, shipment, "send"), step(receiver, shipment, "deliver")
    for stars in (0, 6, 2.5):
        call(sender, path, {"stars": stars}, 422)
    call(sender, path, {"stars": 2})
    call(sender, path, {"stars": 5}, 409)
    call(receiver, path, {"stars": 4})
    assert shipments(call, receiver)["reliability"]["average_stars"] == 2
    assert shipments(call, sender)["reliability"]["average_stars"] == 4


# --- Time and MongoDB -------------------------------------------------------

@pytest.mark.parametrize("accepted, blamed", [(False, "receiver"), (True, "sender")])
def test_shipments_that_never_leave_are_cancelled(call, people, ship, step, accepted, blamed):
    _, sender, receiver = people
    shipment = ship()
    if accepted:
        step(receiver, shipment, "accept")
    asyncio.run(shipment_service.cancel_unsent())
    assert shipments(call, sender)["shipments"][0]["status"] == "pending"
    saved = shipment_store._load()
    saved[0]["created_at"] -= datetime.timedelta(days=8)
    shipment_store._write(saved)
    asyncio.run(shipment_service.cancel_unsent())
    result = shipments(call, sender)["shipments"][0]
    assert result["status"] == "cancelled" and result["expired"] and left(call, sender) == [5000]
    scores = {"sender": shipments(call, sender)["reliability"], "receiver": shipments(call, receiver)["reliability"]}
    assert scores[blamed]["finished"] == 1 and sum(score["finished"] for score in scores.values()) == 1


def test_simultaneous_changes_are_refused(people, ship):
    ship()
    first, second = shipment_store._load() + shipment_store._load()
    assert asyncio.run(shipment_store.save(first)) and not asyncio.run(shipment_store.save(second))


def test_mongodb_leaves_out_old_records(monkeypatch):
    queries = []

    class Cursor:
        def sort(self, *args):
            return self

        def __aiter__(self):
            return self

        async def __anext__(self):
            raise StopAsyncIteration

    class FakeCollection:
        def find(self, query):
            queries.append(query)
            return Cursor()

        async def find_one(self, query):
            queries.append(query)
    monkeypatch.setattr(shipment_store, "settings", load_settings(
        {"MONGODB_URL": "mongodb://unused", "DATABASE_NAME": "x", "SECRET_KEY": "x" * 32}))
    monkeypatch.setattr(shipment_store, "shipment_log_collection", FakeCollection())
    now = utc_now()
    assert asyncio.run(shipment_store.get("0" * 24)) is None and asyncio.run(shipment_store.get("bad")) is None
    asyncio.run(shipment_store.on_the_way("rice", now))
    asyncio.run(shipment_store.of_brokers(["a"]))
    assert queries[0]["sender_id"] == {"$exists": True}
    assert queries[1] == {"crop": "rice", "status": {"$in": ["pending", "in_transit"]}, "created_at": {"$gt": now}}
    assert queries[2] == {"$or": [{"sender_id": {"$in": ["a"]}}, {"receiver_id": {"$in": ["a"]}}]}
