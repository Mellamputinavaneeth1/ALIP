"""Test setup: no internet, no real database and no real API keys."""

import itertools
import os
import socket
import tempfile

# These must be set before any app module is imported. Values set here win over
# backend/.env, so tests can never use a developer's real database or keys.
os.environ.update(
    STORAGE_MODE="local",
    LOCAL_DATA_DIR=tempfile.mkdtemp(prefix="alip-tests-"),
    MONGODB_URL="",
    SECRET_KEY="test-only-secret-key-0123456789abcdef",
    ACCESS_TOKEN_EXPIRE_MINUTES="30",
    WEATHER_API_KEY="",
    GEMINI_API_KEY="",
)

import pytest

_real_connect = socket.socket.connect


def _local_connections_only(self, address):
    if isinstance(address, tuple) and address[0] not in ("127.0.0.1", "::1", "localhost"):
        raise OSError(f"Tests must not use the internet (tried {address[0]})")
    return _real_connect(self, address)


@pytest.fixture(autouse=True)
def no_internet(monkeypatch):
    monkeypatch.setattr(socket.socket, "connect", _local_connections_only)


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient
    from main import app

    with TestClient(app) as test_client:
        yield test_client


PASSWORD = "a-test-password"
_numbers = itertools.count(1)


@pytest.fixture(autouse=True)
def fresh_login_limits():
    from services import login_limiter
    login_limiter.reset()


@pytest.fixture(scope="session")
def new_user(client):
    """Creates and logs in a new user. Returns their login reply plus headers."""
    def create(role, **details):
        account = {
            "full_name": f"Test {role}", "email": f"{role}{next(_numbers)}@example.com",
            "password": PASSWORD, "role": role, **details,
        }
        reply = client.post("/auth/register", json=account)
        assert reply.status_code == 200, reply.text
        user = client.post("/auth/login", json=account).json()
        user["headers"] = {"Authorization": f"Bearer {user['access_token']}"}
        return user
    return create


@pytest.fixture(scope="session")
def farmer(new_user):
    return new_user("farmer")


@pytest.fixture(scope="session")
def broker(new_user):
    return new_user("broker")


class FakeResponse:
    def __init__(self, body, status_code=200):
        self._body = body
        self.status_code = status_code

    def json(self):
        return self._body


@pytest.fixture
def fake_weather(monkeypatch):
    """Replaces OpenWeatherMap with fixed values: 27 C, 60% humidity, no rain."""
    from services import weather_service

    reading = {
        "main": {"temp": 27.0, "feels_like": 28.0, "humidity": 60, "pressure": 1010},
        "wind": {"speed": 2.0},
        "weather": [{"description": "clear sky"}],
    }
    current = {**reading, "name": "Hyderabad", "sys": {"country": "IN"}, "visibility": 10000}
    forecast = {
        "city": {"name": "Hyderabad", "country": "IN"},
        "list": [
            {**reading, "dt_txt": f"2026-01-{day:02d} {hour:02d}:00:00"}
            for day in range(1, 6)
            for hour in range(0, 24, 3)
        ],
    }

    def fake_get(url, params=None, **kwargs):
        return FakeResponse(forecast if "forecast" in url else current)

    monkeypatch.setattr(weather_service.requests, "get", fake_get)
