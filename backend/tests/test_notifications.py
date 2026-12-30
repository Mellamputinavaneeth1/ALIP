"""Module 6: who is told what, and when."""

import asyncio
import datetime
import json
import time

import pytest
from pymongo.errors import ConnectionFailure

from config.clock import india_today, utc_now
from config.settings import load_settings
from services import (
    listing_service, listing_store, notification_service, notification_store, regional_supply_service,
    schedule, supply_alerts, supply_history_service, user_store, weather_alerts,
)
from services.weather_client import WeatherError

LISTING = {"location": "Guntur", "crop_name": "rice", "quantity": 5000, "price": 25}


@pytest.fixture(autouse=True)
def empty_stores():
    for store in (listing_store, supply_history_service, notification_store):
        store.STORE_PATH.unlink(missing_ok=True)


@pytest.fixture
def inbox(client):
    def read(user, **params):
        reply = client.get("/notifications", params=params, headers=user["headers"])
        assert reply.status_code == 200, reply.text
        return reply.json()
    return read


@pytest.fixture
def titles(inbox):
    return lambda user, **params: [note["title"] for note in inbox(user, **params)["notifications"]]


@pytest.fixture
def people(new_user):
    """A farmer in Guntur and a broker, with nothing in their inbox."""
    return new_user("farmer", full_name="Lakshmi", location="Guntur"), new_user("broker", full_name="Arjun")


@pytest.fixture
def post(client):
    def send(user, path, body=None, method="POST"):
        reply = client.request(method, path, json=body, headers=user["headers"])
        assert reply.status_code == 200, reply.text
        return reply.json()
    return send


def add(post, farmer, **changes):
    return post(farmer, "/market/listing/add", {**LISTING, **changes})["listing"]["id"]


def past(region, crop, kilograms, days=8):
    history = supply_history_service._load() + [
        {"region": region, "crop": crop, "total_supply_kg": kilograms, "listing_count": 1, "recorded_at": "",
         "date": f"{india_today() - datetime.timedelta(days=ago)}T00:00:00"} for ago in range(1, days + 1)]
    supply_history_service.STORE_PATH.write_text(json.dumps(history))


def run(work):
    return asyncio.run(work)


# --- Offers and deals -------------------------------------------------------

def test_offer_and_answer(people, post, inbox, titles):
    farmer, broker = people
    listing = add(post, farmer)
    post(broker, f"/market/listings/{listing}/interest", {"offer_price_per_kg": 24})
    note = inbox(farmer)["notifications"][0]
    assert note["title"] == "A broker wants your crop"
    assert "Arjun offers ₹24.00 per kg" in note["message"] and note["link"] == "/my-listings"
    assert titles(broker) == []

    post(farmer, f"/market/listing/{listing}/interest/{broker['user_id']}/accept")
    note = inbox(broker)["notifications"][0]
    assert note["title"] == "Your offer was accepted" and "Lakshmi" in note["message"]
    post(farmer, f"/market/listing/{listing}/status/sold")
    assert titles(broker) == ["Deal completed", "Your offer was accepted"]


def test_rejected_offer(people, post, titles):
    farmer, broker = people
    listing = add(post, farmer)
    post(broker, f"/market/listings/{listing}/interest", {})
    post(farmer, f"/market/listing/{listing}/interest/{broker['user_id']}/reject")
    assert titles(broker) == ["Your offer was not accepted"]


def test_cancelled_deals(people, post, titles):
    farmer, broker = people
    listing = add(post, farmer)
    for cancel in (lambda: post(farmer, f"/market/listing/{listing}/status/release"),
                   lambda: post(broker, f"/market/listings/{listing}/interest/withdraw")):
        post(broker, f"/market/listings/{listing}/interest", {})
        post(farmer, f"/market/listing/{listing}/interest/{broker['user_id']}/accept")
        cancel()
    assert titles(broker).count("Deal cancelled") == 1
    assert titles(farmer).count("Deal cancelled") == 1


@pytest.mark.parametrize("change, title", [
    (("PATCH", "", {**LISTING, "price": 30}), "A listing has changed"),
    (("POST", "/status/withdraw", None), "A listing has closed"),
    (("POST", "/status/sold", None), "A listing has closed"),
])
def test_waiting_brokers_hear_about_changes(people, post, titles, change, title):
    farmer, broker = people
    listing = add(post, farmer)
    post(broker, f"/market/listings/{listing}/interest", {})
    method, path, body = change
    post(farmer, f"/market/listing/{listing}{path}", body, method)
    assert titles(broker) == [title]


def test_expired_listing_is_announced_once(people, post, titles):
    farmer, _ = people
    listing = add(post, farmer)
    run(listing_service.announce_expired())
    assert titles(farmer) == []
    saved = listing_store._load()
    saved[0]["expires_at"] = utc_now() - datetime.timedelta(minutes=5)
    listing_store._write(saved)
    run(listing_service.announce_expired())
    run(listing_service.announce_expired())
    assert titles(farmer) == ["Your listing has expired"]


def test_a_failed_notification_does_not_stop_the_offer(people, post, titles, monkeypatch):
    async def broken(note):
        raise ConnectionFailure("down")
    farmer, broker = people
    listing = add(post, farmer)
    monkeypatch.setattr(notification_store, "insert", broken)
    assert post(broker, f"/market/listings/{listing}/interest", {})["listing"]["my_interest"]["status"] == "pending"


# --- Supply alerts ----------------------------------------------------------

def test_normal_listings_give_no_alert(people, post, titles):
    farmer, broker = people
    for region, crop, price in (("Guntur", "rice", 25), ("Nashik", "onion", 18), ("Indore", "soybean", 70)):
        add(post, farmer, location=region, crop_name=crop, price=price)
    assert titles(broker) == [] and titles(farmer) == []


def test_unusual_supply_is_told_to_brokers_and_local_farmers(people, new_user, post, inbox, titles):
    farmer, broker = people
    elsewhere = new_user("farmer", location="Pune")
    past("guntur", "rice", 1000)
    add(post, farmer)
    note = inbox(broker)["notifications"][0]
    assert note["title"] == "Paddy (unmilled rice): more than usual in Guntur"
    assert "5,000 kg" in note["message"] and "1,000 kg" in note["message"]
    assert note["link"] == "/supply?region=Guntur"
    local = inbox(farmer)["notifications"][0]
    assert local["title"] == note["title"] and local["link"] is None  # that screen is for brokers
    assert titles(elsewhere) == []


def test_open_alert_is_updated_and_then_ended(people, post, inbox):
    farmer, broker = people
    past("guntur", "rice", 1500)
    first = add(post, farmer)
    add(post, farmer, quantity=2000)
    notes = inbox(broker)["notifications"]
    assert len(notes) == 1 and "7,000 kg" in notes[0]["message"] and not notes[0]["ended"]
    post(farmer, f"/market/listing/{first}/status/sold")
    notes = inbox(broker)["notifications"]
    assert notes[0]["ended"] and len(notes) == 1


def test_returning_alert_is_not_new_again(people, post, inbox):
    farmer, broker = people
    past("guntur", "rice", 1000)
    listing = add(post, farmer)
    post(broker, f"/notifications/{inbox(broker)['notifications'][0]['id']}/read")
    post(farmer, f"/market/listing/{listing}/status/withdraw")
    post(farmer, f"/market/listing/{listing}/status/relist")
    result = inbox(broker)
    assert [(note["ended"], note["is_read"]) for note in result["notifications"] if "more" in note["title"]] == [(False, True)]


def test_change_from_high_to_low_is_a_new_alert(people, post, titles):
    farmer, broker = people
    past("guntur", "rice", 3000)
    listing = add(post, farmer)
    post(farmer, f"/market/listing/{listing}/status/sold")
    assert titles(broker) == ["Paddy (unmilled rice): less than usual in Guntur",
                              "Paddy (unmilled rice): more than usual in Guntur"]


def test_small_changes_give_no_alert(people, post, titles):
    farmer, broker = people
    past("guntur", "rice", 100)
    add(post, farmer, quantity=900)
    assert titles(broker) == []


def test_alert_ends_when_the_region_is_no_longer_checked(people, post, inbox):
    run(notification_service.open_alert(
        supply_alerts.key_of("pune", "onion"), "higher", ["broker"], "supply", "Old", "Old"))
    run(regional_supply_service.record_today())
    assert inbox(people[1])["notifications"][0]["ended"]


# --- Weather ----------------------------------------------------------------

def slots(temps, rain=0.0):
    start = datetime.datetime(2026, 5, 1, 6, tzinfo=datetime.timezone.utc)
    step = datetime.timedelta(hours=3)
    return [{"start": start + i * step, "middle": start + i * step + step / 2, "end": start + (i + 1) * step,
             "temp": temp, "rainfall": rain} for i, temp in enumerate(temps)], start


@pytest.mark.parametrize("temps, rain, expected", [
    ([30] * 8, 0, []),
    ([30] * 7 + [40], 0, []),
    ([30] * 7 + [41], 0, ["heat"]),
    ([5] * 8, 0, []),
    ([4] * 8, 0, ["cold"]),
    ([28] * 8, 8, []),        # 64 mm
    ([28] * 8, 8.1, ["rain"]),  # 64.8 mm
    ([30] * 12 + [45] * 4, 0, []),  # more than a day away
])
def test_dangers(temps, rain, expected):
    found, now = slots(temps, rain)
    assert [state for state, _, _ in weather_alerts.dangers(found, now)] == expected


@pytest.fixture
def one_place(monkeypatch):
    async def places():
        return ["guntur", "Guntur, Andhra Pradesh"]
    monkeypatch.setattr(user_store, "farmer_locations", places)


def future_steps(fake, **main):
    first = (int(time.time()) // 10800 + 1) * 10800
    fake.steps = [{**fake.reading(), "dt": first + i * 10800} for i in range(40)]
    for step in fake.steps:
        step["main"] = {**step["main"], **main}


def test_dangerous_weather_reaches_farmers_there(people, new_user, inbox, titles, fake_weather, one_place):
    farmer, broker = people
    future_steps(fake_weather, temp=44.0)
    run(weather_alerts.check_all_places())
    run(weather_alerts.check_all_places())
    note, = inbox(farmer)["notifications"]
    assert note["title"].startswith("Extreme heat in Guntur") and note["severity"] == "danger"
    assert titles(broker) == [] and titles(new_user("farmer", location="Pune")) == []
    assert len({tuple(sorted(params.items())) for _, params in fake_weather.requests}) == 1  # asked once


def test_weather_alert_stays_open_when_the_service_is_down(people, inbox, fake_weather, one_place, monkeypatch):
    farmer, _ = people
    future_steps(fake_weather, temp=44.0)
    run(weather_alerts.check_all_places())

    async def down(*_):
        raise WeatherError("down")
    with monkeypatch.context() as patch:
        patch.setattr(weather_alerts.weather_client, "forecast", down)
        run(weather_alerts.check_all_places())
    assert not inbox(farmer)["notifications"][0]["ended"]

    from services import weather_client
    weather_client.clear_cache()
    future_steps(fake_weather, temp=30.0)
    run(weather_alerts.check_all_places())
    assert inbox(farmer)["notifications"][0]["ended"]


def test_no_weather_check_without_a_key(monkeypatch):
    async def fail():
        raise AssertionError("must not be called")
    monkeypatch.setenv("WEATHER_API_KEY", "")
    monkeypatch.setattr(user_store, "farmer_locations", fail)
    run(weather_alerts.check_all_places())


@pytest.mark.parametrize("place, key", [
    ("Bengaluru", "bangalore"), (" bangalore, Karnataka", "bangalore"), ("Guntur", "guntur"),
    ("Aurangabad, Bihar", "aurangabad, bihar"), ("Satara", "satara")])
def test_place_key(place, key):
    assert notification_service.place_key(place) == key


# --- Shipments --------------------------------------------------------------

def test_shipment_changes(people, client, titles, monkeypatch):
    from routes import region_routes
    _, broker = people

    async def update(shipment_id, status, broker_id):
        return {"broker_id": broker_id, "source_region": "guntur", "destination_region": "hyderabad",
                "crop": "rice", "quantity_kg": 900, "status": status}
    monkeypatch.setattr(region_routes, "update_shipment_status", update)
    client.patch("/market/demand/shipment/1/status/in_transit", headers=broker["headers"])
    client.patch("/market/demand/shipment/1/status/delivered", headers=broker["headers"])
    assert titles(broker) == ["Shipment delivered", "Shipment on its way"]


# --- Reading ----------------------------------------------------------------

def test_people_see_only_their_own(people, new_user, client, inbox):
    farmer, _ = people
    run(notification_service.send(f"user:{farmer['user_id']}", "listing", "Private", "x"))
    note_id = inbox(farmer)["notifications"][0]["id"]
    for other in (new_user("farmer", location="Guntur"), new_user("broker")):
        assert inbox(other)["total"] == 0
        assert client.post(f"/notifications/{note_id}/read", headers=other["headers"]).status_code == 404


def test_reading_is_personal_and_kept_after_a_new_login(client, new_user, inbox, post):
    first, second = new_user("broker"), new_user("broker")
    run(notification_service.send("broker", "supply", "For all", "x"))
    post(first, f"/notifications/{inbox(first)['notifications'][0]['id']}/read")
    assert (inbox(first)["unread"], inbox(second)["unread"]) == (0, 1)
    again = client.post("/auth/login", json={"email": first["email"], "password": "a-test-password"}).json()
    again["headers"] = {"Authorization": f"Bearer {again['access_token']}"}
    result = inbox(again)
    assert result["total"] == 1 and result["notifications"][0]["is_read"]


def test_mark_all_leaves_later_ones_unread(people, client, inbox):
    _, broker = people
    audience = f"user:{broker['user_id']}"
    run(notification_service.send(audience, "listing", "Seen", "x"))
    seen = inbox(broker)["notifications"][0]["created_at"]
    time.sleep(0.05)
    run(notification_service.send(audience, "listing", "Arrived later", "x"))
    reply = client.post("/notifications/read-all", params={"up_to": seen}, headers=broker["headers"])
    assert reply.status_code == 200
    unread = inbox(broker, unread_only=True)
    assert [note["title"] for note in unread["notifications"]] == ["Arrived later"]
    assert client.get("/notifications/unread", headers=broker["headers"]).json()["unread"] == 1


def test_new_users_do_not_get_old_messages(new_user, inbox):
    run(notification_service.send("broker", "supply", "Old message", "x"))
    run(notification_service.open_alert("supply:x:y", "higher", ["broker"], "supply", "Still open", "x"))
    assert [note["title"] for note in inbox(new_user("broker"))["notifications"]] == ["Still open"]


def test_pages(people, inbox):
    _, broker = people
    for number in range(5):
        run(notification_service.send(f"user:{broker['user_id']}", "listing", str(number), "x"))
    pages = [inbox(broker, page=page, page_size=2) for page in (1, 2, 3)]
    assert [note["title"] for page in pages for note in page["notifications"]] == list("43210")
    assert inbox(broker, page=9, page_size=2)["page"] == 3


# --- Schedule and MongoDB ---------------------------------------------------

def test_a_failed_job_runs_again(monkeypatch):
    runs = []

    async def job():
        runs.append(1)
        raise ValueError("problem")

    async def check():
        monkeypatch.setattr(schedule, "JOBS", ((job, 0),))
        async with schedule.running():
            await asyncio.sleep(0.05)
    run(check())
    assert len(runs) > 1


def test_mongodb_queries(monkeypatch):
    calls = []

    class FakeCollection:
        async def update_many(self, query, change):
            calls.append((query, change))

        async def create_index(self, keys, **options):
            calls.append((keys, options))
    monkeypatch.setattr(notification_store, "settings", load_settings(
        {"MONGODB_URL": "mongodb://unused", "DATABASE_NAME": "x", "SECRET_KEY": "x" * 32}))
    monkeypatch.setattr(notification_store, "market_alerts_collection", FakeCollection())
    joined = up_to = utc_now()
    run(notification_store.Inbox("me", ["user:me", "broker"], joined).mark_all_read(up_to))
    assert calls[0] == (
        {"$and": [{"audience": {"$in": ["user:me", "broker"]}, "read_by": {"$ne": "me"},
                   "$or": [{"active": True}, {"created_at": {"$gte": joined}}]},
                  {"created_at": {"$lte": up_to}}]},
        {"$addToSet": {"read_by": "me"}})
    run(notification_store.create_indexes())
    assert calls[2] == ("key", {"unique": True, "name": "one_active_alert", "partialFilterExpression": {"active": True}})
