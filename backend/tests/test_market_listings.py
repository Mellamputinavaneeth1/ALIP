"""Module 5: listings, requests from brokers and regional supply."""

import asyncio
import datetime
import json

import pytest
from bson import ObjectId

from config.clock import INDIA, india_today, utc_now
from config.settings import load_settings
from data import market_info
from data.crops import CROPS, PERISHABILITY_TIERS, resolve_crop
from data.regions import REGIONS
from scripts.standardize_listings import changes_for
from services import listing_store, regional_supply_service, supply_history_service
from services.demand_analysis import find_redistribution_options
from services.listing_service import price_notes
from services.listing_store import Filters


@pytest.fixture(autouse=True)
def empty_market():
    for store in (listing_store, supply_history_service):
        store.STORE_PATH.unlink(missing_ok=True)


LISTING = {"location": "Guntur", "crop_name": "rice", "quantity": 1000, "price": 25}


@pytest.fixture
def add(client, farmer):
    def create(owner=None, **changes):
        reply = client.post("/market/listing/add", json={**LISTING, **changes}, headers=(owner or farmer)["headers"])
        assert reply.status_code == 200, reply.text
        return reply.json()["listing"]
    return create


@pytest.fixture
def search(client, broker):
    def find(**params):
        return client.get("/market/listings", params=params, headers=broker["headers"]).json()
    return find


@pytest.fixture
def act(client, farmer):
    def change(listing, action, owner=None):
        return client.post(f"/market/listing/{listing['id']}/status/{action}", headers=(owner or farmer)["headers"])
    return change


@pytest.fixture
def ask(client, broker):
    def send(listing, who=None, **data):
        return client.post(f"/market/listings/{listing['id']}/interest", json=data, headers=(who or broker)["headers"])
    return send


@pytest.fixture
def answer(client, farmer):
    def send(listing, broker, decision, owner=None):
        return client.post(f"/market/listing/{listing['id']}/interest/{broker['user_id']}/{decision}",
                           headers=(owner or farmer)["headers"])
    return send


def change_saved(listing_id, **changes):
    listings = listing_store._load()
    next(item for item in listings if item["_id"] == listing_id).update(changes)
    listing_store._write(listings)


# --- Reference data ---------------------------------------------------------

def test_every_crop_has_the_data_it_needs():
    traded = set(CROPS) - set(market_info.NOT_LISTED)
    assert set(market_info.PRICE_LIMITS) == traded
    assert {PERISHABILITY_TIERS[crop] for crop in CROPS} <= set(market_info.LISTING_DAYS)
    assert market_info.FAST_PRICES <= traded


def test_reference_data_uses_known_names():
    states = {region["state"] for region in REGIONS.values()}
    tables = [market_info.MAJOR_STATES, market_info.MINOR_STATES, market_info.HARVEST_MONTHS]
    for table in tables:
        assert set(table) <= set(CROPS)
        assert {state for row in table.values() for state in row} <= states
    assert set(market_info.STATE_PRICES) <= states
    for crop in CROPS:
        assert not market_info.MAJOR_STATES[crop] & market_info.MINOR_STATES[crop]


def test_state_and_support_prices_are_inside_the_limits():
    prices = [(crop, price) for row in market_info.STATE_PRICES.values() for crop, price in row.items() if price]
    for crop, price in prices + list(market_info.SUPPORT_PRICE.items()):
        low, high = market_info.PRICE_LIMITS[crop]
        assert low < price < high, (crop, price)


@pytest.mark.parametrize("name, crop", [
    ("Paddy", "rice"), (" KAPAS ", "cotton"), ("tomatoes", "tomato"), ("onion", "onion"), ("mango", None), (None, None)])
def test_crop_names(name, crop):
    assert resolve_crop(name) == crop


# --- Adding a listing -------------------------------------------------------

def test_new_listing_is_visible_to_brokers_with_the_right_owner(client, new_user, search):
    owner = new_user("farmer", full_name="Lakshmi", phone="9876543210")
    sent = {**LISTING, "farmer_name": "Somebody else", "farmer_id": "x", "status": "sold"}
    listing = client.post("/market/listing/add", json=sent, headers=owner["headers"]).json()["listing"]
    found = search()["listings"]
    assert [(item["id"], item["farmer_name"], item["status"]) for item in found] == [(listing["id"], "Lakshmi", "available")]
    assert listing_store._load()[0]["farmer_id"] == owner["user_id"]
    assert found[0]["contact"] is None and "9876543210" not in json.dumps(found)


def test_names_are_standardised(add, search):
    add(location="Bengaluru", crop_name="Paddy")
    add(location="bangalore", crop_name="rice")
    assert {(item["region"], item["crop"]) for item in search()["listings"]} == {("Bangalore", "rice")}


@pytest.mark.parametrize("sent, kilograms", [
    ({"quantity": 12, "unit": "quintal"}, 1200),
    ({"quantity": 1.5, "unit": "tonne"}, 1500),
    ({"quantity": 20, "unit": "bag", "kg_per_container": 75}, 1500),
    ({"quantity": 20, "unit": "kg", "kg_per_container": 75}, 20),
])
def test_units_are_converted(add, sent, kilograms):
    assert add(**sent)["quantity_kg"] == kilograms


def test_price_per_quintal_is_converted(add):
    assert add(price=2500, price_unit="quintal")["price_per_kg"] == 25


@pytest.mark.parametrize("changes, status, words", [
    ({"quantity": 0}, 422, "greater than 0"),
    ({"quantity": -5}, 422, "greater than 0"),
    ({"price": 0}, 422, "greater than 0"),
    ({"quantity": 5}, 400, "between"),
    ({"quantity": 501, "unit": "tonne"}, 400, "between"),
    ({"quantity": 5, "unit": "bag"}, 400, "weight of one bag"),
    ({"quantity": 5, "unit": "crate", "kg_per_container": 500}, 400, "cannot weigh"),
    ({"price": 2500}, 400, "typing error"),
    ({"price": 0.25}, 400, "typing error"),
    ({"location": "Atlantis"}, 400, "not a supported region"),
    ({"crop_name": "mango"}, 400, "not a supported crop"),
    ({"crop_name": "sugarcane", "price": 3.6}, 400, "mill"),
    ({"unit": "sack"}, 422, "Input"),
    ({"moisture_percent": 120}, 422, "less than"),
])
def test_wrong_input_is_explained(client, farmer, changes, status, words):
    reply = client.post("/market/listing/add", json={**LISTING, **changes}, headers=farmer["headers"])
    assert reply.status_code == status
    assert words in reply.text
    assert listing_store._load() == []


def test_empty_optional_fields_are_accepted(add):
    listing = add(variety="", quality="", moisture_percent="", contact="", kg_per_container="")
    assert listing["variety"] is None and listing["moisture_percent"] is None


def test_the_same_price_is_judged_by_state():
    day = market_info.STATE_PRICES_DATE
    assert price_notes("onion", "Chennai", 38, day) == []
    assert "higher than the usual Madhya Pradesh price" in price_notes("onion", "Indore", 38, day)[0]
    assert "lower than the usual Tamil Nadu price" in price_notes("onion", "Chennai", 14, day)[0]


def test_old_prices_are_not_compared():
    late = market_info.STATE_PRICES_DATE + datetime.timedelta(days=8)
    assert price_notes("onion", "Indore", 38, late) == []
    assert not market_info.state_price("onion", "Madhya Pradesh", late)["is_recent"]
    assert market_info.state_price("rice", "Telangana", late)["is_recent"]


def test_warnings_do_not_block(client, farmer):
    sent = {**LISTING, "price": 15, "moisture_percent": 20, "quantity": 60, "unit": "tonne"}
    notes = " ".join(client.post("/market/listing/add", json=sent, headers=farmer["headers"]).json()["notes"])
    assert "support price" in notes and "Moisture above 17%" in notes and "large quantity" in notes


def test_guide_depends_on_the_place(client, farmer):
    def guide(crop, region):
        return client.get("/market/listing/guide", params={"crop": crop, "region": region}, headers=farmer["headers"]).json()
    assert guide("rice", "Guntur")["container"] == {"unit": "bag", "kg": 75}
    assert guide("rice", "Warangal")["container"] == {"unit": "bag", "kg": 40}
    assert guide("rice", "Patna")["container"] is None
    assert "mill" in guide("sugarcane", "Pune")["not_listed"]
    assert guide("onion", "Nashik")["moisture_limit"] is None


# --- Ownership and status ---------------------------------------------------

def test_only_the_owner_can_change_a_listing(client, new_user, add, act, search):
    listing, other = add(), new_user("farmer")
    edit = client.patch(f"/market/listing/{listing['id']}", json={**LISTING, "price": 30}, headers=other["headers"])
    assert edit.status_code == 404
    for action in ("sold", "withdraw", "relist", "release"):
        assert act(listing, action, other).status_code == 404
    assert client.get("/market/listing/mine", headers=other["headers"]).json()["listings"] == []
    assert search()["listings"][0]["price_per_kg"] == 25


def test_owner_can_edit(client, farmer, add, search):
    listing = add()
    changed = {**LISTING, "location": "Pune", "crop_name": "onion", "price": 20}
    assert client.patch(f"/market/listing/{listing['id']}", json=changed, headers=farmer["headers"]).status_code == 200
    assert [(i["region"], i["crop"]) for i in search()["listings"]] == [("Pune", "onion")]


def test_status_changes(client, farmer, add, act, search):
    listing = add()
    assert act(listing, "withdraw").json()["listing"]["status"] == "withdrawn"
    assert search()["total"] == 0
    assert act(listing, "relist").json()["listing"]["status"] == "available"
    assert act(listing, "release").status_code == 409
    assert act(listing, "sold").json()["listing"]["status"] == "sold"
    assert act(listing, "relist").status_code == 409
    edit = client.patch(f"/market/listing/{listing['id']}", json=LISTING, headers=farmer["headers"])
    assert edit.status_code == 409


def test_expired_listing_is_hidden_until_renewed(client, farmer, add, act, ask, search):
    listing = add()
    change_saved(listing["id"], expires_at=utc_now() - datetime.timedelta(minutes=1))
    assert search()["total"] == 0
    assert client.get("/market/listing/mine", headers=farmer["headers"]).json()["listings"][0]["status"] == "expired"
    assert ask(listing).status_code == 409
    act(listing, "relist")
    assert search()["total"] == 1


def test_vegetables_expire_sooner(add):
    def days(listing):
        return (datetime.datetime.fromisoformat(listing["expires_at"]) - utc_now()).days
    assert days(add(crop_name="tomato", price=10)) < days(add())


# --- Requests from brokers --------------------------------------------------

def test_a_listing_leads_to_a_deal(client, new_user, search):
    owner = new_user("farmer", phone="9000000001")
    first, second = new_user("broker", phone="9000000002"), new_user("broker", phone="9000000003")
    listing = client.post("/market/listing/add", json=LISTING, headers=owner["headers"]).json()["listing"]
    url = f"/market/listings/{listing['id']}/interest"
    assert client.post(url, json={"offer_price_per_kg": 24}, headers=first["headers"]).status_code == 200
    client.post(url, json={}, headers=second["headers"])

    mine = client.get("/market/listing/mine", headers=owner["headers"])
    assert "900000000" not in json.dumps(mine.json()["listings"][0]["interests"])  # not yet accepted

    accept = client.post(f"/market/listing/{listing['id']}/interest/{first['user_id']}/accept", headers=owner["headers"])
    result = accept.json()["listing"]
    assert (result["status"], result["agreed_price_per_kg"]) == ("reserved", 24)
    assert {i["broker_id"]: i["broker_phone"] for i in result["interests"]} == {
        first["user_id"]: "9000000002", second["user_id"]: None}
    assert search()["total"] == 0

    def requests(broker):
        return client.get("/market/listings/requests", headers=broker["headers"]).json()["listings"][0]
    assert (requests(first)["contact"], requests(first)["agreed_price_per_kg"]) == ("9000000001", 24)
    assert (requests(second)["contact"], requests(second)["agreed_price_per_kg"]) == (None, None)
    assert first["user_id"] not in json.dumps(requests(second))


def test_only_the_owner_answers_requests(new_user, broker, add, ask, answer):
    listing = add()
    ask(listing)
    assert answer(listing, broker, "accept", new_user("farmer")).status_code == 404
    assert answer(listing, broker, "reject").status_code == 200
    assert answer(listing, broker, "accept").status_code == 409


def test_one_request_at_a_time(add, ask, broker, answer):
    listing = add()
    assert ask(listing).status_code == 200
    assert ask(listing).status_code == 409
    answer(listing, broker, "reject")
    assert ask(listing, offer_price_per_kg=26).status_code == 200


def test_unlikely_offer_is_refused(add, ask):
    assert ask(add(), offer_price_per_kg=2500).status_code == 400


def test_second_request_cannot_be_accepted_after_the_first(new_user, add, ask, answer):
    listing, first, second = add(), new_user("broker"), new_user("broker")
    ask(listing, first)
    ask(listing, second)
    assert answer(listing, first, "accept").status_code == 200
    assert answer(listing, second, "accept").status_code == 409


@pytest.mark.parametrize("by_broker", [True, False])
def test_a_failed_deal_opens_the_listing_again(client, broker, add, ask, answer, act, search, by_broker):
    listing = add()
    ask(listing)
    answer(listing, broker, "accept")
    if by_broker:
        client.post(f"/market/listings/{listing['id']}/interest/withdraw", headers=broker["headers"])
    else:
        act(listing, "release")
    found = search()["listings"][0]
    assert found["my_interest"]["status"] == "cancelled"
    assert found["contact"] is None


def test_changing_the_offer_cancels_waiting_requests(client, farmer, broker, add, ask, answer, search):
    listing = add()
    ask(listing)
    client.patch(f"/market/listing/{listing['id']}", json={**LISTING, "variety": "Sona"}, headers=farmer["headers"])
    assert search()["listings"][0]["my_interest"]["status"] == "pending"
    client.patch(f"/market/listing/{listing['id']}", json={**LISTING, "price": 40}, headers=farmer["headers"])
    assert search()["listings"][0]["my_interest"]["status"] == "outdated"
    assert answer(listing, broker, "accept").status_code == 409


def test_changes_at_the_same_moment_are_not_lost(add):
    listing_id = add()["id"]

    async def two_people():
        first, second = await listing_store.get(listing_id), await listing_store.get(listing_id)
        return await listing_store.save(first), await listing_store.save(second)
    assert asyncio.run(two_people()) == (True, False)


# --- Search -----------------------------------------------------------------

def test_filters(add, search):
    add(price=22)
    add(location="Pune", price=30)
    add(location="Nashik", crop_name="onion", price=18)
    assert search(crop="paddy")["total"] == 2
    assert search(state="Maharashtra")["total"] == 2
    assert search(region="pune")["total"] == 1
    assert search(min_price=20, max_price=25)["total"] == 1
    assert [i["price_per_kg"] for i in search(sort="price_high")["listings"]] == [30, 22, 18]


def test_wrong_filters_are_explained(client, broker):
    for params, status in (({"region": "Atlantis"}, 400), ({"state": "Atlantis"}, 400), ({"sort": "x"}, 422), ({"page": 0}, 422)):
        assert client.get("/market/listings", params=params, headers=broker["headers"]).status_code == status


def test_pages_show_every_listing_once(add, search):
    ids = {add(quantity=100 + number)["id"] for number in range(7)}
    pages = [search(page=number, page_size=3) for number in (1, 2, 3)]
    assert [len(page["listings"]) for page in pages] == [3, 3, 1]
    assert {item["id"] for page in pages for item in page["listings"]} == ids
    assert pages[0]["pages"] == 3 and pages[0]["total"] == 7
    assert search(page=99, page_size=3)["page"] == 3


# --- Regional supply --------------------------------------------------------

def test_totals_are_the_sum_of_open_listings(client, broker, add, act, ask, answer):
    add(quantity=1000, price=20)
    add(quantity=3000, price=30)
    act(add(quantity=700), "sold")
    act(add(quantity=800), "withdraw")
    reserved = add(quantity=900)
    ask(reserved)
    answer(reserved, broker, "accept")
    supply = client.get("/market/supply/Guntur", headers=broker["headers"]).json()
    row = supply["crops"][0]
    assert (supply["total_quantity_kg"], row["quantity_kg"], row["listings"]) == (4000, 4000, 2)
    assert (row["average_price"], row["min_price"], row["max_price"]) == (27.5, 20, 30)
    summary = client.get("/market/summary", headers=broker["headers"]).json()
    assert summary["regional_summary"] == {"guntur": {"rice": 4000}}
    assert summary["total_listings"] == 2


def test_one_crop_in_all_regions(client, broker, add):
    add(quantity=500)
    add(quantity=900, location="Patna")
    regions = client.get("/market/supply/crop/rice", headers=broker["headers"]).json()["regions"]
    assert [(row["region"], row["quantity_kg"]) for row in regions] == [("Patna", 900), ("Guntur", 500)]


@pytest.mark.parametrize("quantity, past, level", [
    (100, [100] * 6, "unknown"),
    (100, [100] * 7, "usual"),
    (69, [100] * 7, "lower"),
    (131, [100] * 7, "higher"),
    (100, [100] * 6 + [9000], "usual"),   # one unusual day changes nothing
    (50, [0] * 7, "higher"),
])
def test_supply_level(quantity, past, level):
    assert regional_supply_service.supply_level(quantity, past)["level"] == level


def test_the_same_supply_is_judged_by_each_regions_past(client, broker, add):
    today = india_today()
    supply_history_service.STORE_PATH.write_text(json.dumps([
        {"region": region, "crop": "rice", "total_supply_kg": usual, "listing_count": 1,
         "date": f"{today - datetime.timedelta(days=ago)}T00:00:00", "recorded_at": ""}
        for region, usual in (("guntur", 1000), ("jaipur", 100)) for ago in range(1, 9)
    ]))
    add()
    add(location="Jaipur", price=40)

    def level(region):
        return client.get(f"/market/supply/{region}", headers=broker["headers"]).json()["crops"][0]["comparison"]["level"]
    assert (level("Guntur"), level("Jaipur")) == ("usual", "higher")


def test_season_and_area_differ_by_state():
    assert market_info.is_harvest_time("onion", "Maharashtra", 1) is True
    assert market_info.is_harvest_time("onion", "Madhya Pradesh", 1) is False
    assert market_info.is_harvest_time("onion", "Delhi", 1) is None
    assert market_info.production_role("onion", "Maharashtra") == "major"
    assert market_info.production_role("onion", "Delhi") == "minor"
    assert market_info.production_role("onion", "Karnataka") is None


def test_no_listings_is_not_a_shortage(client, broker, add):
    add(quantity=50_000)
    alert = client.get("/market/demand/Guntur", headers=broker["headers"]).json()["alerts"][0]
    assert alert["type"] == "oversupply" and alert["redistribution_options"] == []
    demand = client.get("/market/demand/Pune", params={"crop": "rice"}, headers=broker["headers"]).json()
    assert demand["alerts"] == []
    supply = {"guntur": {"rice": 50_000}, "vijayawada": {"rice": 100}}
    assert [o["region"] for o in find_redistribution_options(supply, "guntur", "rice", "oversupply")] == ["Vijayawada"]


def test_alert_times_are_indian(client, broker, add):
    add(quantity=50_000)
    alert = client.get("/market/demand/Guntur", headers=broker["headers"]).json()["alerts"][0]
    shown = datetime.datetime.strptime(alert["time"], "%d %b %Y, %H:%M").replace(tzinfo=INDIA)
    assert abs(utc_now() - shown) < datetime.timedelta(minutes=2)


# --- Daily record -----------------------------------------------------------

def history(region, crop):
    days = asyncio.run(supply_history_service.get_supply_history(region, crop))
    return [(day["total_supply_kg"], day["listing_count"]) for day in days]


def test_daily_supply_follows_the_listings(add, act):
    listing = add(quantity=1000)
    add(quantity=500)
    assert history("Guntur", "rice") == [(1500, 2)]
    act(listing, "sold")
    assert history("Guntur", "rice") == [(500, 1)]


def test_moving_a_listing_updates_both_regions(client, farmer, add):
    listing = add()
    client.patch(f"/market/listing/{listing['id']}", json={**LISTING, "location": "Patna"}, headers=farmer["headers"])
    assert history("Guntur", "rice") == [(0, 0)]
    assert history("Patna", "rice") == [(1000, 1)]


def test_a_supply_that_expired_is_recorded_as_zero(add):
    listing = add()
    change_saved(listing["id"], expires_at=utc_now() - datetime.timedelta(minutes=1))
    asyncio.run(regional_supply_service.record_today())
    assert history("Guntur", "rice") == [(0, 0)]


def test_analysis_does_not_change_the_record(client, broker):
    client.get("/market/demand/analysis/Guntur/rice/99999", headers=broker["headers"])
    assert history("Guntur", "rice") == []


# --- Older listings ---------------------------------------------------------

def test_old_listings_get_standard_names():
    old = {"location": "bengaluru", "crop_name": "paddy", "status": "available"}
    changes, unknown = changes_for(old, utc_now())
    assert (changes["location"], changes["crop_name"], unknown) == ("bangalore", "rice", [])
    assert changes["expires_at"] > utc_now()
    changes, unknown = changes_for({"location": "Atlantis", "crop_name": "mango", "status": "sold"}, utc_now())
    assert changes == {} and len(unknown) == 2


def test_old_listing_without_the_new_fields_can_be_read(search, ask):
    listing_store._write([{
        "_id": "old-1", "farmer_name": "A", "location": "guntur", "crop_name": "rice", "quantity_kg": 10,
        "price_per_kg": 20, "status": "available", "contact": "9000000009", "created_at": utc_now(),
    }])
    found = search()["listings"][0]
    assert found["id"] == "old-1" and found["contact"] is None and not found["has_owner"]
    assert ask(found).status_code == 409


# --- MongoDB mode -----------------------------------------------------------

@pytest.fixture
def mongo(monkeypatch):
    class FakeCollection:
        def __init__(self):
            self.calls = []

        async def replace_one(self, query, listing):
            self.calls.append((query, listing))
            return type("Result", (), {"matched_count": 0})

        async def find_one(self, query):
            time = datetime.datetime(2026, 12, 30, 6)
            return {"_id": query["_id"], "created_at": time, "interests": [{"created_at": time}]}

    fake = FakeCollection()
    monkeypatch.setattr(listing_store, "settings", load_settings(
        {"MONGODB_URL": "mongodb://unused", "DATABASE_NAME": "x", "SECRET_KEY": "x" * 32}))
    monkeypatch.setattr(listing_store, "market_collection", fake)
    return fake


def test_mongodb_listing_has_the_same_shape(mongo):
    listing = asyncio.run(listing_store.get("0" * 24))
    assert listing["_id"] == "0" * 24
    assert listing["created_at"].tzinfo and listing["interests"][0]["created_at"].tzinfo
    assert asyncio.run(listing_store.get("not-an-id")) is None


def test_mongodb_save_checks_the_version(mongo):
    assert asyncio.run(listing_store.save({"_id": "0" * 24, "version": 4, "status": "sold"})) is False
    query, saved = mongo.calls[0]
    assert query == {"_id": ObjectId("0" * 24), "version": 4}
    assert saved == {"version": 5, "status": "sold"}


def test_mongodb_query():
    now = utc_now()
    query = Filters(crop="rice", regions=["guntur"], min_price=20, now=now).as_query()
    assert query == {
        "status": "available", "$or": [{"expires_at": {"$gt": now}}, {"expires_at": None}],
        "crop_name": "rice", "location": {"$in": ["guntur"]}, "price_per_kg": {"$gte": 20},
    }
