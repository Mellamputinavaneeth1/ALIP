"""Phase 0 checks: settings, shared tables, local mode and app startup."""

import asyncio

import pytest

from config.settings import SettingsError, load_settings
from data.crops import CROPS
from data.regions import REGION_ALIASES, REGIONS, STATE_TO_REFERENCE_REGION, resolve_region

SECRET = "x" * 32


# --- Settings ---------------------------------------------------------------

def test_missing_settings_are_all_reported():
    with pytest.raises(SettingsError) as error:
        load_settings({})
    for name in ("MONGODB_URL", "DATABASE_NAME", "SECRET_KEY"):
        assert name in str(error.value)


def test_local_mode_needs_no_database():
    assert load_settings({"STORAGE_MODE": "local", "SECRET_KEY": SECRET}).uses_local_storage


def test_error_never_shows_the_secret():
    with pytest.raises(SettingsError) as error:
        load_settings({"STORAGE_MODE": "local", "SECRET_KEY": "short-secret"})
    assert "short-secret" not in str(error.value)


@pytest.mark.parametrize("minutes", ["0", "-5", "abc"])
def test_bad_token_lifetime_is_rejected(minutes):
    with pytest.raises(SettingsError):
        load_settings({"STORAGE_MODE": "local", "SECRET_KEY": SECRET, "ACCESS_TOKEN_EXPIRE_MINUTES": minutes})


# --- Shared tables ----------------------------------------------------------

def test_region_table_is_complete():
    assert len(REGIONS) == 51  # 45 documented + 6 already supported by the code
    for name, region in REGIONS.items():
        assert 8 <= region["lat"] <= 35 and 68 <= region["lng"] <= 90, name
        assert region["region_type"] in ("urban", "semi-urban", "rural"), name
        assert region["market_size"] in ("small", "medium", "large"), name
        assert region["population_density"] > 0, name


def test_aliases_and_states_point_to_real_regions():
    for target in [*REGION_ALIASES.values(), *STATE_TO_REFERENCE_REGION.values()]:
        assert resolve_region(target)


@pytest.mark.parametrize("text, expected", [
    ("hyderabad", "Hyderabad"),
    ("  Bengaluru ", "Bangalore"),
    ("Guntur, Andhra Pradesh", "Guntur"),
    ("patna", "Patna"),
    ("pat", None),
    ("", None),
    (None, None),
])
def test_resolve_region(text, expected):
    assert resolve_region(text) == expected


def test_alerts_and_ranking_use_the_same_regions():
    from services.demand_analysis import REGION_COORDINATES
    from services.region_service import get_all_regions
    assert set(REGION_COORDINATES) == {name.lower() for name in get_all_regions()}


# --- App --------------------------------------------------------------------

def test_app_starts(client):
    assert client.get("/").json()["status"] == "running"
    assert client.get("/health/database").json() == {"database": "local files"}


def test_region_and_crop_lists(client):
    assert client.get("/market/regions/all").json()["regions"] == list(REGIONS)
    assert client.get("/market/crops/all").json()["crops"] == list(CROPS)


@pytest.mark.parametrize("region", list(REGIONS))
def test_every_region_can_be_analysed(client, region):
    result = client.get(f"/market/demand/analysis/{region}/rice/5000").json()
    assert result["success"], result
    assert result["region"] == region


def test_register_login_and_listing_work_without_a_database(client):
    account = {"full_name": "Test Farmer", "email": "farmer@example.com",
               "password": "a-test-password", "role": "farmer"}
    assert client.post("/auth/register", json=account).status_code == 200
    login = client.post("/auth/login", json=account)
    assert login.status_code == 200 and login.json()["access_token"]

    listing = {"farmer_name": "Test Farmer", "location": "Guntur",
               "crop_name": "rice", "quantity_kg": 500, "price_per_kg": 22}
    assert client.post("/market/listing/add", json=listing).status_code == 200
    assert client.get("/market/supply/guntur").json()["supply"]["rice"]["total_quantity_kg"] == 500


def test_database_only_feature_gives_503_in_local_mode(client):
    response = client.get("/market/demand/shipments/some-broker")
    assert response.status_code == 503


def test_crop_recommendation_uses_weather(client, fake_weather):
    result = client.post("/crop/recommend", json={"location": "Hyderabad", "season": "kharif"}).json()
    assert len(result["recommendations"]) == 3
    assert result["weather_source"] == "openweathermap"


def test_weather_dashboard(client, fake_weather):
    result = client.get("/weather/dashboard/Hyderabad").json()
    assert result["success"]
    assert 0 <= result["farm_score"] <= 100


def test_indexes_are_created_with_a_unique_day(monkeypatch):
    from services import supply_history_service as service
    calls = []

    class FakeCollection:
        async def create_index(self, keys, **options):
            calls.append((keys, options))

    monkeypatch.setattr(service, "supply_history_collection", FakeCollection())
    asyncio.run(service.create_indexes())
    assert [name for name, _ in calls[0][0]] == ["region", "crop", "date"]
    assert calls[0][1]["unique"] is True
