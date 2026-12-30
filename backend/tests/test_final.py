"""Phase 8: the whole journey, request limits, disease detection without a model and sample data."""

import asyncio
import io
import json

import pytest
from PIL import Image

from config.settings import SettingsError, load_settings, settings
from middleware.request_guard import JSON_LIMIT, PHOTO_LIMIT
from services import (
    disease_service, listing_store, local_auth_store, notification_store, shipment_store, supply_history_service,
)

STORES = (listing_store, notification_store, shipment_store, supply_history_service)


@pytest.fixture(autouse=True)
def empty_stores():
    for store in STORES:
        store.STORE_PATH.unlink(missing_ok=True)


def photo(size=(300, 300), kind="PNG"):
    data = io.BytesIO()
    Image.new("RGB", size, "green").save(data, kind)
    return data.getvalue()


def send_photo(client, user, content, name="leaf.png", kind="image/png"):
    return client.post("/disease/predict", files={"file": (name, content, kind)}, headers=user["headers"])


# --- Section 5.3 of the document --------------------------------------------

def test_from_crop_choice_to_delivery(client, new_user, fake_weather):
    farmer = new_user("farmer", full_name="Lakshmi", location="Guntur", phone="9000000001")
    sender = new_user("broker", full_name="Arjun", location="Guntur", phone="9000000002")
    receiver = new_user("broker", full_name="Meena", location="Hyderabad", phone="9000000003")

    def call(user, method, path, body=None):
        reply = client.request(method, path, json=body, headers=user["headers"])
        assert reply.status_code == 200, (path, reply.text)
        return reply.json()

    # 1. Which crop fits
    advice = call(farmer, "POST", "/crop/recommend", {"location": "Guntur", "season": "kharif"})
    assert advice["success"]
    # 2. Weather advice while it grows. (Disease detection waits for its model.)
    assert call(farmer, "GET", "/weather/dashboard/Guntur?crops=tomato")["success"]
    # 3. The harvest is listed
    listing = call(farmer, "POST", "/market/listing/add",
                   {"location": "Guntur", "crop_name": "tomato", "quantity": 5000, "price": 10})["listing"]["id"]
    # 4. Brokers can find it
    found = call(sender, "GET", "/market/listings?crop=tomato&region=Guntur")["listings"]
    assert [item["id"] for item in found] == [listing]
    # 5. The broker checks the region and buys
    call(sender, "GET", "/market/supply/Guntur")
    call(sender, "POST", f"/market/listings/{listing}/interest", {"offer_price_per_kg": 9.5})
    call(farmer, "POST", f"/market/listing/{listing}/interest/{sender['user_id']}/accept")
    # 6 and 7. Other markets are compared, with a reason for every factor
    analysis = call(sender, "GET", "/market/demand/analysis/Guntur/tomato/5000?bought_at=9.5&top_n=10")
    assert analysis["source"]["oversupplied"]
    place = next(item for item in analysis["destinations"] if item["region"] == "Hyderabad")
    assert len(place["factors"]) == 7 and place["brokers"][0]["id"] == receiver["user_id"]
    # 8. The shipment is sent and followed
    shipment = call(sender, "POST", "/market/shipments", {
        "listing_id": listing, "destination_region": "Hyderabad", "quantity_kg": place["quantity_kg"],
        "receiver_id": receiver["user_id"], "price_per_kg": 13})["shipment"]["id"]
    for user, step in ((receiver, "accept"), (sender, "send"), (receiver, "deliver")):
        call(user, "POST", f"/market/shipments/{shipment}/{step}")
    call(sender, "POST", f"/market/shipments/{shipment}/rating", {"stars": 5})
    assert call(receiver, "GET", "/market/shipments")["reliability"]["score"] > 65
    # Shipments between brokers do not concern the farmer
    kinds = {note["kind"] for note in call(farmer, "GET", "/notifications")["notifications"]}
    assert "shipment" not in kinds


# --- Request limits ---------------------------------------------------------

def test_large_requests_are_refused(client, farmer):
    login = {"email": "a@example.com", "password": "x" * JSON_LIMIT}
    assert client.post("/auth/login", json=login).status_code == 413
    reply = send_photo(client, farmer, b"x" * (PHOTO_LIMIT + 1))
    assert reply.status_code == 413 and "10 MB" in reply.json()["detail"]


def test_size_is_also_counted_without_a_stated_length(client):
    parts = (b" " * 1024 for _ in range(JSON_LIMIT // 1024 + 2))  # sent in chunks
    reply = client.post("/auth/login", content=parts, headers={"Content-Type": "application/json"})
    assert "content-length" not in reply.request.headers
    assert reply.status_code == 413


def test_replies_have_safe_headers(client):
    for reply in (client.get("/"), client.get("/auth/me"), client.post("/auth/login", content=b"x" * (JSON_LIMIT + 1))):
        assert reply.headers["x-content-type-options"] == "nosniff"
        assert reply.headers["x-frame-options"] == "DENY"
        assert reply.headers["cache-control"] == "no-store"


def test_a_website_can_read_the_size_error(client):
    reply = client.post("/auth/login", content=b"x" * (JSON_LIMIT + 1), headers={"Origin": "http://localhost:3000"})
    assert reply.headers["access-control-allow-origin"] == "http://localhost:3000"


# --- Disease detection ------------------------------------------------------

def test_no_diagnosis_without_the_trained_model(client, farmer, monkeypatch):
    monkeypatch.setattr(disease_service, "MODEL_READY", False)
    reply = send_photo(client, farmer, photo())
    assert reply.status_code == 503 and reply.json() == {"detail": disease_service.NOT_READY}


def test_bad_photos_are_refused(client, farmer, monkeypatch):
    monkeypatch.setattr(disease_service, "MODEL_READY", True)
    assert send_photo(client, farmer, b"not a photo").status_code == 400
    monkeypatch.setattr(disease_service, "MAX_PIXELS", 299 * 300)
    reply = send_photo(client, farmer, photo())
    assert reply.status_code == 400 and "too many pixels" in reply.json()["detail"]
    assert send_photo(client, farmer, b"text", "a.txt", "text/plain").status_code == 400


def test_internal_errors_stay_in_the_log(client, farmer, monkeypatch):
    def broken(image):
        raise RuntimeError(r"C:\secret\path")
    monkeypatch.setattr(disease_service, "MODEL_READY", True)
    monkeypatch.setattr(disease_service, "transform", broken)
    reply = send_photo(client, farmer, photo())
    assert reply.status_code == 500 and "secret" not in reply.text


# --- Sample data ------------------------------------------------------------

def test_demo_data_never_reaches_a_real_database():
    values = {"SECRET_KEY": "x" * 32, "DEMO_DATA": "true", "MONGODB_URL": "mongodb://unused", "DATABASE_NAME": "x"}
    with pytest.raises(SettingsError, match="DEMO_DATA"):
        load_settings(values)
    assert load_settings({**values, "STORAGE_MODE": "local"}).demo_data
    assert not settings.demo_data


def test_server_says_whether_it_shows_sample_data(client):
    assert client.get("/").json()["demo"] is False


def test_demo_data_is_complete_and_labelled(client, monkeypatch, tmp_path):
    from scripts import demo_data
    for store in (*STORES, local_auth_store):
        monkeypatch.setattr(store, "STORE_PATH", tmp_path / store.STORE_PATH.name)
    asyncio.run(demo_data.create("a-test-password"))

    people = local_auth_store._load_users()
    assert len(people) == len(demo_data.PEOPLE)
    assert all(person["full_name"].endswith("(demo)") and person["email"].endswith("@example.com") for person in people)
    shipments = shipment_store._load()
    assert sorted(item["status"] for item in shipments) == ["delivered", "delivered", "in_transit"]
    for item in shipments:
        steps = [item[name] for name in ("created_at", "accepted_at", "sent_at", "delivered_at") if item[name]]
        assert steps == sorted(steps)

    login = client.post("/auth/login", json={"email": "broker@example.com", "password": "a-test-password"}).json()
    headers = {"Authorization": f"Bearer {login['access_token']}"}
    result = client.get("/market/demand/analysis/Guntur/tomato/300", headers=headers).json()
    assert result["source"]["oversupplied"] and result["source"]["z"]["anomaly_level"] == "critical"
