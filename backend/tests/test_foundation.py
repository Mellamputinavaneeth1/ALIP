"""Phase 0 checks: settings, shared tables, local mode and app startup."""

import asyncio
import sys
from pathlib import Path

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


def test_region_and_crop_lists(client, farmer):
    assert client.get("/market/regions/all", headers=farmer["headers"]).json()["regions"] == list(REGIONS)
    assert client.get("/market/crops/all", headers=farmer["headers"]).json()["crops"] == list(CROPS)


@pytest.mark.parametrize("region", list(REGIONS))
def test_every_region_can_be_analysed(client, broker, region):
    result = client.get(f"/market/demand/analysis/{region}/rice/5000", headers=broker["headers"]).json()
    assert result["success"], result
    assert result["region"] == region


def test_listing_works_without_a_database(client, farmer, broker):
    listing = {"location": "Guntur", "crop_name": "rice", "quantity": 500, "price": 22}
    assert client.post("/market/listing/add", json=listing, headers=farmer["headers"]).status_code == 200
    crops = client.get("/market/supply/guntur", headers=broker["headers"]).json()["crops"]
    assert [(row["crop"], row["quantity_kg"]) for row in crops] == [("rice", 500)]


def test_crop_recommendation_uses_weather(client, farmer, fake_weather):
    result = client.post("/crop/recommend", json={"location": "Hyderabad", "season": "kharif"},
                         headers=farmer["headers"]).json()
    assert len(result["recommendations"]) == 3
    assert result["weather_source"] == "openweathermap"


def test_weather_dashboard(client, farmer, fake_weather):
    result = client.get("/weather/dashboard/Hyderabad", headers=farmer["headers"]).json()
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

def test_server_image_has_every_folder_the_app_uses():
    backend = Path(__file__).resolve().parents[1]
    kept = {line[1:].strip() for line in (backend / ".dockerignore").read_text(encoding="utf-8").splitlines() if line.startswith("!")}
    files = [Path(module.__file__) for module in list(sys.modules.values()) if getattr(module, "__file__", None)]
    used = {file.relative_to(backend).parts[0] for file in files if file.is_relative_to(backend)}
    assert {"main.py", "ml", "services"} <= used  # the app is loaded
    assert used - {"venv", "tests"} <= kept
