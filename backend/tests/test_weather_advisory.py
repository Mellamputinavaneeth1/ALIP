"""Module 4: weather advice."""

import asyncio
import dataclasses
import datetime
import time

import httpx
import pytest

from services import disease_weather, weather_client, weather_insights, weather_rules
from services.weather_rules import Conditions

NORMAL = Conditions(temp_low=27, temp_high=27, humidity=60, wind=4, rain=0, rain_soon=0,
                    rain_today=0, rain_24h=0, rain_tomorrow=0, rain_two_days=0)


def status(activity, **changes):
    return weather_rules.evaluate(dataclasses.replace(NORMAL, **changes))[activity]["status"]


@pytest.fixture
def dashboard(client, farmer, fake_weather):
    def get(location="Hyderabad", **params):
        return client.get(f"/weather/dashboard/{location}", params=params, headers=farmer["headers"])
    return get


# ── Farm score: just below, at and above every documented limit ───────────────

@pytest.mark.parametrize("name, value, expected", [
    ("TEMPERATURE_RANGE", 19.9, 99), ("TEMPERATURE_RANGE", 20, 100), ("TEMPERATURE_RANGE", 32, 100),
    ("TEMPERATURE_RANGE", 33, 90), ("TEMPERATURE_RANGE", 42, 0), ("TEMPERATURE_RANGE", 50, 0), ("TEMPERATURE_RANGE", 5, 0),
    ("HUMIDITY_RANGE", 39, 98), ("HUMIDITY_RANGE", 40, 100), ("HUMIDITY_RANGE", 70, 100),
    ("HUMIDITY_RANGE", 71, 97), ("HUMIDITY_RANGE", 100, 0),
    ("WIND_RANGE", 0, 100), ("WIND_RANGE", 5, 100), ("WIND_RANGE", 6, 95), ("WIND_RANGE", 15, 50),
    ("WIND_RANGE", 24, 5), ("WIND_RANGE", 25, 0), ("WIND_RANGE", 40, 0),
    ("RAIN_RANGE", 0, 100), ("RAIN_RANGE", 1, 90), ("RAIN_RANGE", 5, 50), ("RAIN_RANGE", 10, 0), ("RAIN_RANGE", 60, 0),
])
def test_factor_scores(name, value, expected):
    from config import weather_limits
    assert weather_rules.scale(value, *getattr(weather_limits, name)) == expected


def test_weights_match_the_document():
    from config.weather_limits import SCORE_WEIGHTS
    assert SCORE_WEIGHTS == {"temperature": .20, "humidity": .20, "wind": .15, "rainfall": .20,
                             "environmental_risk": .15, "field_conditions": .10}
    assert sum(SCORE_WEIGHTS.values()) == pytest.approx(1)


def test_farm_score_is_the_weighted_sum():
    total, parts = weather_rules.farm_score(37, 60, 15, 0, {"score": 50, "evapotranspiration_mm": 5})
    assert (parts["temperature"]["score"], parts["wind"]["score"], parts["environmental_risk"]["score"]) == (50, 50, 70)
    assert total == round(.2 * 50 + .2 * 100 + .15 * 50 + .2 * 100 + .15 * 70 + .1 * 50)


# ── Activities: just below, at and above every documented limit ───────────────

@pytest.mark.parametrize("activity, changes, expected", [
    ("spraying", {}, "safe"),
    ("spraying", {"wind": 9.9}, "safe"), ("spraying", {"wind": 10}, "warning"),
    ("spraying", {"wind": 15}, "warning"), ("spraying", {"wind": 15.1}, "unsafe"),
    ("spraying", {"humidity": 79}, "safe"), ("spraying", {"humidity": 80}, "warning"),
    ("spraying", {"humidity": 90}, "warning"), ("spraying", {"humidity": 91}, "unsafe"),
    ("spraying", {"rain": 0.1}, "unsafe"), ("spraying", {"rain_soon": 0.1}, "unsafe"),
    ("irrigation", {"rain_today": 5}, "safe"), ("irrigation", {"rain_today": 5.1}, "unsafe"),
    ("irrigation", {"rain_tomorrow": 0.1}, "warning"),
    ("irrigation", {"rain_today": 6, "rain_tomorrow": 6}, "unsafe"),
    ("fertilizer", {"rain_24h": 0.1}, "unsafe"), ("fertilizer", {"rain": 0.1}, "unsafe"),
    ("fertilizer", {"humidity": 85}, "safe"), ("fertilizer", {"humidity": 86}, "warning"),
    ("harvesting", {"rain_today": 0.1}, "unsafe"), ("harvesting", {"humidity": 85}, "safe"),
    ("harvesting", {"humidity": 86}, "unsafe"), ("harvesting", {"rain_two_days": 0.1}, "warning"),
    ("field_work", {"temp_high": 42}, "safe"), ("field_work", {"temp_high": 42.1}, "unsafe"),
    ("field_work", {"temp_low": 5}, "safe"), ("field_work", {"temp_low": 4.9}, "unsafe"),
    ("field_work", {"rain_today": 2}, "safe"), ("field_work", {"rain_today": 2.1}, "warning"),
    ("field_work", {"rain_today": 10}, "warning"), ("field_work", {"rain_today": 10.1}, "unsafe"),
])
def test_activity_limits(activity, changes, expected):
    assert status(activity, **changes) == expected


# ── Evaporation estimate ──────────────────────────────────────────────────────

def test_solar_radiation_matches_the_fao_example():
    # FAO-56, example 8: 20 degrees south on 3 September gives 32.2
    assert weather_rules.solar_radiation(-20, datetime.date(2025, 9, 3)) == pytest.approx(32.2, abs=0.1)


def test_field_conditions_are_labelled_as_an_estimate():
    day = datetime.date(2026, 5, 1)
    dry = weather_rules.field_conditions(26, 40, 0, 17.4, day)
    wet = weather_rules.field_conditions(24, 28, 40, 17.4, day)
    assert dry["is_estimate"] and dry["soil_moisture_trend"] == "drier" and 4 < dry["evapotranspiration_mm"] < 9
    assert wet["soil_moisture_trend"] == "wetter" and wet["score"] == 0


# ── Dashboard ─────────────────────────────────────────────────────────────────

def test_good_weather(dashboard):
    result = dashboard().json()
    assert result["location"] == "Hyderabad, Telangana"
    assert result["farm_score"] >= 95 and result["alerts"] == []
    assert {op["status"] for op in result["operations"].values()} == {"safe"}
    assert datetime.datetime.fromisoformat(result["updated_at"]).tzinfo
    assert "general limits" in result["guidance_note"]
    assert result["insights_source"] == "rules"
    assert len(result["forecast"]) == 5


def test_forecast_times_are_indian_time(dashboard):
    result = dashboard().json()
    assert result["hourly"][0]["end"] == "2026-01-02T08:30:00+05:30"
    assert result["best_spray_window"]["start"] == "2026-01-02T08:30:00+05:30"
    assert result["best_spray_window"]["end"] == "2026-01-02T11:30:00+05:30"


def test_spray_window_is_in_daytime_and_skips_bad_periods(dashboard, fake_weather):
    for step in fake_weather.steps[:4]:  # until 17:30 today
        step["wind"] = {"speed": 5}
    window = dashboard().json()["best_spray_window"]
    assert window["start"] == "2026-01-03T05:30:00+05:30"

    for step in fake_weather.steps:
        step["rain"] = {"3h": 1}
    weather_client.clear_cache()
    assert dashboard().json()["best_spray_window"]["available"] is False


def test_rain_later_today(dashboard, fake_weather):
    fake_weather.steps[2]["rain"] = {"3h": 6}  # 11:30 to 14:30 today
    fake_weather.steps[2]["weather"] = [{"main": "Rain", "description": "moderate rain"}]
    result = dashboard().json()
    status = {name: op["status"] for name, op in result["operations"].items()}
    assert status == {"spraying": "safe", "irrigation": "unsafe", "fertilizer": "unsafe",
                      "harvesting": "unsafe", "field_work": "warning"}
    # 08:30 to 11:30 is dry, but the rain after it would wash the spray off.
    assert result["best_spray_window"]["start"] == "2026-01-02T14:30:00+05:30"
    assert [day["condition_group"] for day in result["forecast"][:2]] == ["Rain", "Clear"]
    assert result["current"]["rain_today"] == 6 and result["forecast"][0]["rainfall"] == 6


def test_rain_tomorrow(dashboard, fake_weather):
    fake_weather.steps[10]["rain"] = {"3h": 3}  # 11:30 to 14:30 tomorrow
    result = dashboard().json()
    status = {name: op["status"] for name, op in result["operations"].items()}
    assert status == {"spraying": "safe", "irrigation": "warning", "fertilizer": "safe",
                      "harvesting": "warning", "field_work": "safe"}
    today, tomorrow = result["weekly_calendar"][:2]
    assert "Spraying" in today["schedule"]["morning"]["recommended"]
    assert "Spraying" in tomorrow["schedule"]["afternoon"]["avoid"]
    assert "Fertilizer" in tomorrow["schedule"]["morning"]["avoid"]
    assert tomorrow["day_rating"] != "optimal"


def test_plan_does_not_promise_beyond_the_forecast(dashboard):
    last = dashboard().json()["weekly_calendar"][-1]["schedule"]
    listed = {name for period in last.values() for group in period.values() for name in group}
    assert "Spraying" in listed and "Harvesting" not in listed


def test_harvest_window_counts_all_dry_days():
    def day(number, rain):
        return {"date": f"2026-01-0{number}", "rainfall": rain, "humidity": 60}
    window = weather_rules.best_harvest_window([day(1, 2), day(2, 0), day(3, 0), day(4, 0), day(5, 1)])
    assert (window["start_date"], window["dry_days"]) == ("2026-01-02", 3)
    assert weather_rules.best_harvest_window([day(1, 0), day(2, 1), day(3, 0)])["available"] is False


@pytest.mark.parametrize("values, title", [
    ((41, 60, 5, 0), "Extreme heat"), ((4, 60, 5, 0), "Risk of frost"), ((27, 60, 5, 11), "Heavy rain"),
    ((27, 60, 16, 0), "Strong wind"), ((27, 91, 5, 0), "Very high humidity"),
])
def test_alerts(values, title):
    assert [alert["title"] for alert in weather_rules.alerts(*values)] == [title]


# ── Weather client ────────────────────────────────────────────────────────────

def test_repeated_requests_use_the_cache(dashboard, client, farmer, fake_weather):
    dashboard()
    first = len(fake_weather.requests)
    dashboard("hyderabad")
    client.post("/crop/recommend", json={"location": "Hyderabad", "season": "kharif"}, headers=farmer["headers"])
    assert first == len(fake_weather.requests) == 2


def test_requests_are_encrypted(dashboard, fake_weather):
    dashboard()
    assert all(url.startswith("https://") for url, _ in fake_weather.requests)


@pytest.mark.parametrize("problem, requests", [
    (httpx.ConnectError("failed: ?appid=secret-key"), 2), (500, 2), (401, 1), (429, 1),
])
def test_weather_service_down(dashboard, fake_weather, caplog, problem, requests):
    fake_weather.problem = problem
    reply = dashboard()
    assert reply.status_code == 503 and "not responding" in reply.json()["detail"]
    assert len(fake_weather.requests) == 2 * requests  # current weather and forecast
    assert "secret-key" not in reply.text + caplog.text


def test_slow_weather_service_gives_up_within_seconds(dashboard, monkeypatch):
    async def never(url, params):
        await asyncio.sleep(60)

    monkeypatch.setattr(weather_client, "_send", never)
    started = time.monotonic()
    assert dashboard().status_code == 503
    assert time.monotonic() - started < 7


def test_missing_key_is_explained(client, farmer):
    reply = client.get("/weather/dashboard/Hyderabad", headers=farmer["headers"])
    assert reply.status_code == 503 and "not set up" in reply.json()["detail"]


def test_unknown_place(dashboard):
    reply = dashboard("Qwertyville")
    assert reply.status_code == 404 and "Qwertyville" in reply.json()["detail"]


def test_places_with_the_same_name_use_the_state(dashboard, fake_weather):
    fake_weather.places = [
        {"name": "Aurangabad", "state": "Maharashtra", "lat": 19.88, "lon": 75.34},
        {"name": "Aurangabad", "state": "Bihar", "lat": 24.75, "lon": 84.37},
    ]
    assert dashboard("Aurangabad, Bihar").json()["location"] == "Aurangabad, Bihar"
    assert fake_weather.requests[-1][1]["lat"] == 24.75
    assert dashboard("Aurangabad, Kerala").status_code == 404


def test_shipment_weather_uses_the_same_client(fake_weather):
    from services.weather_risk_service import fetch_forecast
    fake_weather.steps[0]["rain"] = {"3h": 7}
    entries = asyncio.run(fetch_forecast(17.4, 78.5))
    assert len(entries) == 40 and entries[0]["rain_mm"] == 7
    asyncio.run(fetch_forecast(17.4, 78.5))
    assert len(fake_weather.requests) == 1


# ── Diseases ──────────────────────────────────────────────────────────────────

def test_disease_risk_tells_farmers_to_check_first(dashboard, fake_weather):
    fake_weather.current["main"].update(temp=20, humidity=90)
    risk = dashboard(crops="tomato").json()["crop_disease_risk"]
    assert list(risk) == ["tomato"]
    assert risk["tomato"]["risk"] == "HIGH" and risk["tomato"]["action"].startswith("Check the plants first")


def test_confirmed_disease_gets_a_plan_only_for_its_owner(client, new_user, fake_weather):
    from services import disease_scan_store
    owner, other = new_user("farmer"), new_user("farmer")
    scan = {"scan_id": "scan-1", "user_id": owner["user_id"], "location": "Hyderabad", "crop": "tomato",
            "disease": "Late Blight", "active": True, "created_at": "2026-01-01"}
    asyncio.run(disease_scan_store.save(scan))
    fake_weather.steps[10]["rain"] = {"3h": 3}

    def plans(user, place="Hyderabad"):
        reply = client.get(f"/weather/dashboard/{place}", headers=user["headers"]).json()
        return reply["diagnosed_disease_action_plan"], reply["crop_disease_risk"]["tomato"]["confirmed"]

    (plan,), confirmed = plans(owner)
    assert confirmed and plan["threat_level"] == "HIGH" and "late blight" in plan["spray_action"]
    assert "Fri, 2 Jan, 8:30 am to 11:30 am" in plan["spray_action"]
    assert "3 mm of rain is forecast for Sat, 3 Jan." in plan["weather_catalyst"]
    assert plan["created_at"] == "2026-01-01T00:00:00+00:00"  # the app needs the time zone to show the right day
    assert plans(other) == ([], False)
    assert plans(owner, "Guntur") == ([], False)


def test_plan_never_suggests_spraying_without_a_safe_time():
    scans = [{"scan_id": "1", "crop": "corn", "disease": "Common Rust"}]
    plan, = disease_weather.action_plans(scans, 25, 60, [], {"available": False})
    assert "wait for better weather" in plan["spray_action"]


def test_many_places_share_one_secure_setup(monkeypatch):
    """Preparing it for each of 20 requests made all of them too slow."""
    used = []

    class Client(httpx.AsyncClient):
        def __init__(self, verify=True, **settings):
            used.append(verify)
            super().__init__(transport=httpx.MockTransport(lambda request: httpx.Response(200, json={})), **settings)
    monkeypatch.setattr(httpx, "AsyncClient", Client)
    for _ in range(2):
        asyncio.run(weather_client._send(weather_client.FORECAST_URL, {}))
    assert used == [weather_client._SECURE] * 2

# ── Gemini wording ────────────────────────────────────────────────────────────

SENTENCES = ["Wind is 20 km/h, so spray would drift to other fields."]


@pytest.mark.parametrize("reply, accepted", [
    ('["The wind is 20 km/h. Your spray can blow into other fields."]', True),
    ('["The wind is 12 km/h. Your spray can blow into other fields."]', False),       # other number
    ('["The wind is 20 km/h. It is safe to spray."]', False),                         # new advice
    ('["The wind is 20 km/h."]', False),                                              # advice lost
    ('["The wind is 20 km/h and spray drifts.", "Harvest now."]', False),             # extra sentence
    ("not json", False), ("", False),
])
def test_gemini_cannot_change_the_meaning(monkeypatch, reply, accepted):
    async def ask(sentences, api_key):
        return reply

    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr(weather_insights, "_ask_gemini", ask)
    sentences, source = asyncio.run(weather_insights.reword(SENTENCES))
    assert (sentences != SENTENCES) == accepted
    assert source == ("gemini" if accepted else "rules")


def test_slow_gemini_falls_back_to_the_rules(monkeypatch):
    async def ask(sentences, api_key):
        await asyncio.sleep(60)

    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr(weather_insights, "TIMEOUT_SECONDS", 0.05)
    monkeypatch.setattr(weather_insights, "_ask_gemini", ask)
    assert asyncio.run(weather_insights.reword(SENTENCES)) == (SENTENCES, "rules")
