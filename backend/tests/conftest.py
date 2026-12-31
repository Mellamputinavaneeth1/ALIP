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
    CLIENT_IP_HEADER="",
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


@pytest.fixture(autouse=True)
def fresh_weather_cache():
    from services import weather_client, weather_insights
    weather_client.clear_cache()
    weather_insights.clear_cache()


class FakeWeather:
    """Stands in for OpenWeatherMap. The time is 2 January 2026, 06:30 in India."""

    NOW = 1767315600

    def __init__(self):
        self.requests = []     # (address, parameters)
        self.problem = None    # an exception to raise or a status code to return
        self.places = []       # replies of the place search
        self.current = {"dt": self.NOW, **self.reading(), "visibility": 10000}
        # Steps end at 08:30, 11:30, 14:30 ... in India
        self.steps = [{"dt": self.NOW + 7200 + i * 10800, **self.reading()} for i in range(40)]

    @staticmethod
    def reading():
        return {
            "main": {"temp": 27.0, "feels_like": 28.0, "humidity": 60, "pressure": 1010},
            "wind": {"speed": 1.0},
            "weather": [{"main": "Clear", "description": "clear sky"}],
        }

    async def send(self, url, params):
        import httpx
        self.requests.append((url, params))
        if isinstance(self.problem, Exception):
            raise self.problem
        if self.problem:
            return httpx.Response(self.problem, json={"message": "problem"})
        if "geo/1.0" in url:
            return httpx.Response(200, json=self.places)
        if "forecast" in url:
            return httpx.Response(200, json={"city": {"timezone": 19800}, "list": self.steps})
        return httpx.Response(200, json=self.current)


@pytest.fixture
def fake_weather(monkeypatch):
    """27 C, 60% humidity, light wind and no rain, unless the test changes it."""
    from services import weather_client
    fake = FakeWeather()
    monkeypatch.setenv("WEATHER_API_KEY", "secret-key")
    monkeypatch.setattr(weather_client, "_send", fake.send)
    return fake
