"""Module 1 checks: accounts, tokens, roles and ownership."""

import asyncio
import dataclasses
import re
from datetime import datetime, timedelta, timezone

import pytest
from jose import jwt
from pymongo.errors import ConnectionFailure, DuplicateKeyError

from config.settings import SettingsError, load_settings, settings
from tests.conftest import PASSWORD
from main import app
from routes import auth
from services import disease_scan_store, login_limiter, user_store

PUBLIC = {("GET", "/"), ("GET", "/health/database"), ("POST", "/auth/register"), ("POST", "/auth/login")}
OPEN_TO_BOTH_ROLES = {
    "/auth/me", "/notifications", "/notifications/unread", "/notifications/read-all",
    "/notifications/{notification_id}/read", "/market/thresholds", "/market/crops/all",
    "/market/regions/all", "/market/regions/info/{region}",
    "/market/regions/nearest/{region}/{crop}", "/market/regions/distance/{region1}/{region2}",
}
FARMER_PREFIXES = ("/disease", "/weather", "/crop", "/market/listing/")

# Every API route, read from the app itself, so a new unprotected route fails.
ROUTES = sorted(
    (method.upper(), path)
    for path, methods in app.openapi()["paths"].items()
    for method in methods
)
PROTECTED = [route for route in ROUTES if route not in PUBLIC]


def call(client, method, path, headers=None):
    return client.request(method, re.sub(r"{\w+}", "1", path), headers=headers)


def token(**changes):
    claims = {"sub": "someone", "exp": datetime.now(timezone.utc) + timedelta(minutes=5), **changes}
    claims = {key: value for key, value in claims.items() if value is not None}
    return jwt.encode(claims, settings.secret_key, algorithm="HS256")


# --- Access to routes -------------------------------------------------------

def test_route_list_is_read_correctly():
    assert PUBLIC <= set(ROUTES)
    assert len(PROTECTED) > 25


@pytest.mark.parametrize("method, path", PROTECTED)
def test_no_token_gives_401(client, method, path):
    assert call(client, method, path).status_code == 401


@pytest.mark.parametrize("method, path", [r for r in PROTECTED if r[1] not in OPEN_TO_BOTH_ROLES])
def test_wrong_role_gives_403(client, farmer, broker, method, path):
    wrong_user = broker if path.startswith(FARMER_PREFIXES) else farmer
    assert call(client, method, path, wrong_user["headers"]).status_code == 403


def test_bad_tokens_are_rejected(client, farmer):
    user_id = farmer["user_id"]
    past = datetime.now(timezone.utc) - timedelta(minutes=1)
    bad_tokens = {
        "nonsense": "abc",
        "expired": token(sub=user_id, exp=past),
        "no expiry": token(sub=user_id, exp=None),
        "no user": token(sub=None),
        "unknown user": token(sub="nobody"),
        "other key": jwt.encode({"sub": user_id, "exp": datetime.now(timezone.utc) + timedelta(minutes=5)}, "x" * 32),
    }
    for reason, bad in bad_tokens.items():
        reply = client.get("/auth/me", headers={"Authorization": f"Bearer {bad}"})
        assert reply.status_code == 401, reason
    good = client.get("/auth/me", headers={"Authorization": f"Bearer {token(sub=user_id)}"})
    assert good.status_code == 200


def test_only_listed_websites_may_call_the_api(client):
    ask = {"Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "authorization"}
    allowed = client.options("/auth/me", headers={"Origin": "http://localhost:3000", **ask})
    other = client.options("/auth/me", headers={"Origin": "https://evil.example", **ask})
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "access-control-allow-origin" not in other.headers


@pytest.mark.parametrize("name, value", [("ALLOWED_ORIGINS", "*"), ("ALGORITHM", "none")])
def test_unsafe_settings_are_rejected(name, value):
    with pytest.raises(SettingsError, match=name):
        load_settings({"STORAGE_MODE": "local", "SECRET_KEY": "x" * 32, name: value})


def test_api_documentation_is_only_shown_on_this_computer(client):
    def is_online(origins):
        return load_settings({"STORAGE_MODE": "local", "SECRET_KEY": "x" * 32, "ALLOWED_ORIGINS": origins}).is_online

    assert client.get("/docs").status_code == 200
    assert not is_online("http://localhost:3000,http://127.0.0.1:3000")
    assert is_online("http://localhost:3000,https://alip.example")
    assert is_online("https://localhost.evil.example")


# --- Registration and login -------------------------------------------------

def register(client, **changes):
    account = {"full_name": "A", "email": "new@example.com", "password": PASSWORD, "role": "farmer", **changes}
    return client.post("/auth/register", json=account)


@pytest.mark.parametrize("changes", [
    {"email": "not-an-email"},
    {"password": "short"},
    {"password": "é" * 40},  # 80 bytes, more than bcrypt can use
    {"full_name": "   "},
    {"role": "admin"},
    {"phone": "call me"},
    {"location": "12345"},
])
def test_invalid_registration_is_rejected(client, changes):
    assert register(client, **changes).status_code == 422


def test_blank_optional_fields_are_accepted(client):
    assert register(client, email="blank@example.com", phone="", location="").status_code == 200


def test_email_ignores_letter_case(client):
    assert register(client, email="Mixed.Case@Example.com").status_code == 200
    assert register(client, email="mixed.case@example.com").status_code == 400
    reply = client.post("/auth/login", json={"email": "MIXED.CASE@example.com", "password": PASSWORD})
    assert reply.status_code == 200
    assert reply.json()["email"] == "mixed.case@example.com"


def test_password_is_never_returned(client, new_user):
    user = new_user("farmer")
    replies = [
        client.post("/auth/login", json={"email": user["email"], "password": PASSWORD}),
        client.get("/auth/me", headers=user["headers"]),
        client.patch("/auth/me", json={"phone": "9876543210"}, headers=user["headers"]),
    ]
    for reply in replies:
        assert reply.status_code == 200
        assert "password" not in reply.text and "$2b$" not in reply.text


def test_rejected_forms_do_not_repeat_the_password(client):
    too_short = register(client, password="secret7")
    missing_field = client.post("/auth/register", json={"email": "a@example.com", "password": "secret-word"})
    assert too_short.status_code == missing_field.status_code == 422
    assert "secret" not in too_short.text + missing_field.text
    assert "at least 8 characters" in too_short.json()["detail"][0]["msg"]


def test_repeated_wrong_passwords_are_blocked(client, new_user, monkeypatch):
    user = new_user("farmer")
    wrong = {"email": user["email"], "password": "wrong-password"}
    right = {"email": user["email"], "password": PASSWORD}
    for _ in range(login_limiter.MAX_FAILURES):
        assert client.post("/auth/login", json=wrong).status_code == 401
    blocked = client.post("/auth/login", json=right)
    assert blocked.status_code == 429
    assert 0 < int(blocked.headers["retry-after"]) <= login_limiter.WINDOW_SECONDS

    later = login_limiter.time.monotonic() + login_limiter.WINDOW_SECONDS + 1
    monkeypatch.setattr(login_limiter.time, "monotonic", lambda: later)
    assert client.post("/auth/login", json=right).status_code == 200


def test_new_accounts_are_limited(client, monkeypatch):
    for number in range(login_limiter.MAX_REGISTRATIONS):
        assert register(client, email=f"many{number}@example.com").status_code == 200
    blocked = register(client, email="one-more@example.com")
    assert blocked.status_code == 429
    assert 0 < int(blocked.headers["retry-after"]) <= login_limiter.REGISTRATION_SECONDS
    known = {"email": "many0@example.com", "password": PASSWORD}
    assert client.post("/auth/login", json=known).status_code == 200  # logging in still works

    later = login_limiter.time.monotonic() + login_limiter.REGISTRATION_SECONDS + 1
    monkeypatch.setattr(login_limiter.time, "monotonic", lambda: later)
    assert register(client, email="one-more@example.com").status_code == 200


def test_limits_count_each_visitor_behind_a_hosting_service(client, monkeypatch):
    def sign_up(number, address):
        body = {"full_name": "Visitor", "email": f"visitor{number}@example.com", "password": PASSWORD, "role": "farmer"}
        return client.post("/auth/register", json=body, headers={"X-Real-IP": address}).status_code
    limit = login_limiter.MAX_REGISTRATIONS

    monkeypatch.setattr(auth, "settings", dataclasses.replace(auth.settings, client_ip_header="X-Real-IP"))
    assert [sign_up(n, "203.0.113.1") for n in range(limit + 1)] == [200] * limit + [429]
    assert sign_up("-other", "203.0.113.2") == 200

    # Without the setting the header is ignored, so nobody can invent addresses
    login_limiter.reset()
    monkeypatch.setattr(auth, "settings", dataclasses.replace(auth.settings, client_ip_header=""))
    assert [sign_up(f"-invented{n}", f"203.0.113.{n}") for n in range(limit + 1)] == [200] * limit + [429]


def test_successful_login_resets_the_count(client, new_user):
    user = new_user("farmer")
    for password in ["wrong-password"] * 4 + [PASSWORD] + ["wrong-password"] * 4:
        client.post("/auth/login", json={"email": user["email"], "password": password})
    reply = client.post("/auth/login", json={"email": user["email"], "password": PASSWORD})
    assert reply.status_code == 200


# --- Profiles ---------------------------------------------------------------

def test_users_only_reach_their_own_profile(client, new_user):
    first, second = new_user("farmer"), new_user("farmer")
    client.patch("/auth/me", json={"full_name": "Changed"}, headers=first["headers"])
    assert client.get("/auth/me", headers=first["headers"]).json()["full_name"] == "Changed"
    assert client.get("/auth/me", headers=second["headers"]).json()["full_name"] == "Test farmer"
    assert client.get(f"/auth/profile/{second['user_id']}", headers=first["headers"]).status_code == 404


def test_broker_storage_is_kept_after_logging_in_again(client, new_user):
    broker = new_user("broker")
    assert broker["storage_capacity"] is None
    storage = {"cold_storage_kg": 500, "dry_storage_kg": 1000, "open_yard_kg": 0}
    client.patch("/auth/me", json={"storage_capacity": storage}, headers=broker["headers"])
    again = client.post("/auth/login", json={"email": broker["email"], "password": PASSWORD})
    assert again.json()["storage_capacity"] == storage


@pytest.mark.parametrize("change, status", [
    ({"role": "broker"}, 422),
    ({"email": "other@example.com"}, 422),
    ({"storage_capacity": {"cold_storage_kg": 5}}, 400),  # this user is a farmer
    ({}, 400),
])
def test_forbidden_profile_changes(client, farmer, change, status):
    assert client.patch("/auth/me", json=change, headers=farmer["headers"]).status_code == status


def test_negative_storage_is_rejected(client, broker):
    change = {"storage_capacity": {"cold_storage_kg": -1}}
    assert client.patch("/auth/me", json=change, headers=broker["headers"]).status_code == 422


def test_phone_can_be_cleared(client, new_user):
    user = new_user("farmer", phone="9876543210")
    assert user["phone"] == "9876543210"
    reply = client.patch("/auth/me", json={"phone": ""}, headers=user["headers"])
    assert reply.json()["phone"] is None


# --- Ownership of other records ---------------------------------------------

def test_disease_scans_are_private(client, new_user):
    owner, other = new_user("farmer"), new_user("farmer")
    scan = {"scan_id": "scan-1", "user_id": owner["user_id"], "location": "Guntur",
            "crop": "tomato", "disease": "Tomato - Late Blight", "active": True, "created_at": "2026-01-01"}
    asyncio.run(disease_scan_store.save(scan))

    def scans(user, place="Guntur"):
        return client.get(f"/disease/active-scans/{place}", headers=user["headers"]).json()["count"]

    assert (scans(owner), scans(owner, "all"), scans(owner, "Pune"), scans(other, "all")) == (1, 1, 0, 0)

    # Another farmer cannot resolve it. (503: local mode has no database to look further in.)
    refused = client.post("/disease/scan/scan-1/resolve", headers=other["headers"])
    assert refused.status_code in (404, 503)
    assert scans(owner) == 1
    assert client.post("/disease/scan/scan-1/resolve", headers=owner["headers"]).status_code == 200
    assert scans(owner) == 0


# --- MongoDB mode -----------------------------------------------------------

@pytest.fixture
def mongo_users(monkeypatch):
    """Makes user_store use MongoDB, with a collection the test can set up."""
    class FakeUsers:
        async def find_one(self, query, **options):
            return None

    fake = FakeUsers()
    monkeypatch.setattr(user_store, "settings", load_settings(
        {"MONGODB_URL": "mongodb://unused", "DATABASE_NAME": "x", "SECRET_KEY": "x" * 32}))
    monkeypatch.setattr(user_store, "users_collection", fake)
    return fake


def test_same_email_registered_at_the_same_moment(mongo_users):
    async def insert_one(user):
        raise DuplicateKeyError("duplicate")
    mongo_users.insert_one = insert_one
    with pytest.raises(user_store.EmailAlreadyUsed):
        asyncio.run(user_store.insert({"email": "a@example.com"}))


def test_no_local_login_when_mongodb_is_down(client, farmer, mongo_users):
    """This farmer exists in the local file, which must not be used here."""
    async def find_one(query, **options):
        raise ConnectionFailure("down")
    mongo_users.find_one = find_one
    reply = client.post("/auth/login", json={"email": farmer["email"], "password": PASSWORD})
    assert reply.status_code == 503


def test_malformed_user_id_is_not_an_error(mongo_users):
    assert asyncio.run(user_store.find_by_id("not-an-object-id")) is None
