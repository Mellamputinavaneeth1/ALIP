"""Module 7: demand estimate, calculations and the ranking of markets."""

import asyncio
import datetime
import json

import pytest

from config.clock import india_today, utc_now
from data.crops import CROPS
from data.market_info import NOT_LISTED
from data.regions import REGIONS
from ml import demand_training
from services import (
    listing_store, market_ranking_service as ranking, reliability_service, shipment_store, supply_history_service,
    user_store,
)
from services.demand_ml_service import ALIP_SHARE, MODEL_PATH, NotSupported, daily_need
from services.net_return_service import Costs, account, cheapest_truck, costs_for, net_at_home, net_if_sent
from services.price_trajectory_service import compute_price_trajectory
from services.seasonal_context_service import PATTERNS, get_seasonal_context
from services.shipment_service import calculate_transport_cost
from services.supply_history_service import compute_zscore
from services.urgency_service import compute_urgency
from services.weather_risk_service import level_of, route_risk

TRADED = set(CROPS) - set(NOT_LISTED)


# --- Demand estimate --------------------------------------------------------

def test_every_region_and_crop_has_a_row_with_a_source():
    rows = demand_training.load_rows()
    assert {(row["region"], row["crop"]) for row in rows} == {(r, c) for r in REGIONS for c in TRADED}
    for row in rows:
        assert row["population_source"] and row["use_source"] and row["quality"] in ("estimate", "rough")
        assert row["daily_need_kg"] == pytest.approx(row["population"] * row["kg_per_person_month"] / 30, rel=0.01)


def test_the_file_matches_its_script():
    from scripts.build_demand_data import rows
    saved = demand_training.load_rows()
    assert [(row["region"], row["crop"], row["daily_need_kg"]) for row in rows()] == [
        (row["region"], row["crop"], row["daily_need_kg"]) for row in saved]


def test_training_never_sees_the_tested_region(monkeypatch):
    seen = []

    def method(training, testing):
        seen.append({row["region"] for row in training} & {row["region"] for row in testing})
        return [1.0] * len(testing)
    monkeypatch.setattr(demand_training, "METHODS", {"check": method})
    demand_training.evaluate()
    assert seen == [set()] * demand_training.FOLDS


def test_saved_results_belong_to_the_current_data():
    info = json.loads((MODEL_PATH.parent / "demand_model_info.json").read_text(encoding="utf-8"))
    results = info["results"]
    assert info["rows"] == len(demand_training.load_rows())
    assert results["gradient_boosting"]["r2_of_logs"] > 0.95
    assert results["gradient_boosting"]["mae_kg_per_day"] < results["same_value_for_every_region"]["mae_kg_per_day"] / 2


def test_prediction_is_close_to_the_estimate_and_uses_the_share():
    for row in demand_training.load_rows():
        need = daily_need(row["region"], row["crop"])
        assert need["daily_need_kg"] == pytest.approx(row["daily_need_kg"], rel=0.25), (row["region"], row["crop"])
        assert need["threshold_kg"] == pytest.approx(need["daily_need_kg"] * ALIP_SHARE, abs=0.2)


@pytest.mark.parametrize("region, crop", [("Guntur", "mango"), ("Guntur", "sugarcane"), ("Atlantis", "rice")])
def test_unknown_names_are_refused(client, broker, region, crop):
    with pytest.raises(NotSupported):
        daily_need(region, crop)
    for path in (f"analysis/{region}/{crop}/500", f"threshold/{region}/{crop}"):
        assert client.get(f"/market/demand/{path}", headers=broker["headers"]).status_code == 400


# --- Z-score, urgency, price path, season -----------------------------------

NORMAL = [90, 110] * 5  # average 100, spread 10


@pytest.mark.parametrize("supply, level", [
    (114, "normal"), (115, "elevated"), (124, "elevated"), (125, "significant"), (134, "significant"),
    (135, "critical"), (86, "normal"), (85, "elevated"), (65, "critical")])
def test_zscore_limits_of_the_document(supply, level):
    result = compute_zscore(NORMAL, supply)
    assert result["anomaly_level"] == level
    if level != "normal":
        assert ("above" if supply > 100 else "below") in result["interpretation"]


@pytest.mark.parametrize("past", [[], [500] * 6, [500] * 10])
def test_no_zscore_without_enough_variation(past):
    result = compute_zscore(past, 1400)
    assert result["z_score"] is None and result["anomaly_level"] == "unknown"


def test_large_oversupply_is_urgent():
    assert compute_urgency(2.04, 2.8, "rapidly_increasing", "rice", 3)["score"] >= 7


def test_perishable_crop_is_more_urgent():
    tomato, rice = compute_urgency(1.4, 0, "stable", "tomato"), compute_urgency(1.4, 0, "stable", "rice")
    assert (tomato["perishability_tier"], rice["perishability_tier"]) == (1, 3)
    assert tomato["score"] == 2 * rice["score"]


def test_no_oversupply_is_never_urgent():
    assert compute_urgency(1.0, 5, "rapidly_increasing", "tomato", 9)["label"] == "WATCH"


def test_urgency_without_a_zscore():
    result = compute_urgency(2, None, "unknown", "rice")
    assert result["score"] == 6 and "Z-score" not in result["reasoning"]


def test_price_falls_but_not_below_floor():
    prices = compute_price_trajectory("tomato", 30, 10.0)["day_prices"]
    assert prices[0] == 30 and prices == sorted(prices, reverse=True)
    assert prices[-1] == 9.0  # 30% of the base price


def test_seasonal_patterns():
    assert len(PATTERNS) == 10 and set(PATTERNS) <= set(CROPS)
    growing = get_seasonal_context("rice", "rapidly_increasing", month=10)
    assert growing["is_peak_month"] and not growing["self_correction_likely"]
    assert get_seasonal_context("rice", "stable", month=10)["self_correction_likely"]
    assert get_seasonal_context("potato", month=2)["is_peak_month"]
    here = get_seasonal_context("tomato", month=12, harvest_here=True)
    assert "harvest time" in here["reasoning"] and "unusual" not in here["recommendation"]
    december = get_seasonal_context("tomato", month=12)
    assert december["has_pattern"] and not december["is_peak_month"] and "January" in december["reasoning"]
    assert not get_seasonal_context("banana", month=5)["has_pattern"]


# --- Transport and weather --------------------------------------------------

def test_transport_rates():
    assert calculate_transport_cost(200, 500, "small")["total_cost"] == 5000
    assert calculate_transport_cost(200, 500, "medium")["total_cost"] == 7000
    assert calculate_transport_cost(200, 500, "large")["total_cost"] == 10000


def test_a_large_load_needs_more_trucks():
    cost = calculate_transport_cost(100, 10_001, "medium")
    assert (cost["trucks"], cost["total_cost"]) == (2, 7000)


START = datetime.datetime(2026, 1, 2, tzinfo=datetime.timezone.utc)


def forecast(rain=0.0, wind=5.0, temp=28.0, days=range(5)):
    """Five days; the given weather only on `days`, otherwise calm."""
    steps = []
    for number in range(40):
        bad = number // 8 in days
        steps.append({"dt": START + datetime.timedelta(hours=3 * number), "rain_mm": rain / 8 if bad else 0,
                      "wind_kmh": wind if bad else 5, "temp": temp if bad else 28})
    return steps


def route(crop="tomato", **places):
    calm = {"at the source": forecast(), "halfway": forecast(), "at the destination": forecast()}
    return route_risk({**calm, **{name.replace("_", " "): value for name, value in places.items()}}, crop)


@pytest.mark.parametrize("weather, level", [
    ({}, "LOW"), ({"rain": 4.8}, "LOW"), ({"rain": 5}, "MEDIUM"), ({"rain": 15}, "HIGH"), ({"rain": 30}, "CRITICAL"),
    ({"wind": 19}, "LOW"), ({"wind": 20}, "MEDIUM"), ({"wind": 40}, "HIGH"), ({"wind": 60}, "CRITICAL"),
    ({"temp": 34}, "LOW"), ({"temp": 35}, "MEDIUM"), ({"temp": 40}, "HIGH"), ({"temp": 45}, "CRITICAL")])
def test_rain_wind_and_heat_count_at_every_place(weather, level):
    for place in ("at_the_source", "halfway", "at_the_destination"):
        assert route(**{place: forecast(**weather)})["level"] == level, place


def test_perishable_crops_lose_more_points():
    risks = {crop: route(crop, halfway=forecast(rain=20)) for crop in ("tomato", "maize", "rice")}
    assert {risk["level"] for risk in risks.values()} == {"HIGH"}
    full = risks["rice"]["score"]
    assert risks["tomato"]["score"] == pytest.approx(full * 0.5, abs=1)
    assert risks["maize"]["score"] == pytest.approx(full * 0.7, abs=1)


@pytest.mark.parametrize("crop, days, wait", [
    ("tomato", [0], 1), ("tomato", [0, 1], 2), ("tomato", [0, 1, 2], 0), ("rice", [0, 1, 2], 3), ("rice", [2], 0)])
def test_timing(crop, days, wait):
    assert route(crop, at_the_destination=forecast(rain=35, days=days))["send_day"] == wait


def test_missing_weather_is_neutral_and_labelled():
    risk = route(halfway=[])
    assert (risk["score"], risk["level"]) == (50, "UNKNOWN")


def test_levels():
    assert [level_of(score) for score in (100, 81, 80, 56, 55, 26, 25, 0)] == [
        "LOW", "LOW", "MEDIUM", "MEDIUM", "HIGH", "HIGH", "CRITICAL", "CRITICAL"]


# --- Reliability ------------------------------------------------------------

def deal(status="delivered", hours=1, stars=None, cancelled_by=None, accepted=True, expired=False):
    start = utc_now()
    return {"sender_id": "s", "receiver_id": "r", "status": status, "created_at": start,
            "accepted_at": start + datetime.timedelta(hours=hours) if accepted else None,
            "cancelled_by": cancelled_by, "expired": expired,
            "ratings": [{"rater_id": "s", "stars": stars}] if stars else []}


def reliability(*deals, who="r"):
    return reliability_service.score_of(who, list(deals))


def test_new_broker_is_neutral():
    assert reliability()["score"] == 65
    assert reliability(deal("pending", accepted=False), deal("in_transit"))["score"] == 65


def test_bayesian_correction():
    few = reliability(*[deal(stars=5)] * 2)
    many = reliability(*[deal(stars=5)] * 48, *[deal("cancelled", cancelled_by="r", stars=None)] * 2)
    assert few["parts"]["completion"] == pytest.approx(66.7) and many["parts"]["completion"] == pytest.approx(92.6)
    assert many["score"] > few["score"] > 65


def test_only_broken_agreements_count():
    refused = deal("cancelled", cancelled_by="r", accepted=False)
    by_sender = deal("cancelled", cancelled_by="s")
    ignored = deal("cancelled", cancelled_by="r", accepted=False, expired=True)
    assert reliability(refused)["finished"] == reliability(by_sender)["finished"] == 0
    assert reliability(ignored)["finished"] == 1 and reliability(ignored)["score"] < 65
    assert reliability(by_sender, who="s")["finished"] == 1


@pytest.mark.parametrize("hours, score", [(3.9, 100), (4, 75), (12, 50), (24, 25)])
def test_response_time_is_from_request_to_acceptance(hours, score):
    assert reliability(deal(hours=hours))["parts"]["response"] == score
    assert reliability(deal(hours=hours), who="s")["parts"]["response"] == 65  # the sender was not asked


def test_own_rating_does_not_count_for_oneself():
    assert reliability(deal(stars=1), who="s")["ratings"] == 0
    assert reliability(deal(stars=4))["average_stars"] == 4


# --- Ranking ----------------------------------------------------------------

@pytest.fixture(autouse=True)
def empty_stores():
    for store in (listing_store, supply_history_service, shipment_store):
        store.STORE_PATH.unlink(missing_ok=True)


@pytest.fixture
def brokers(monkeypatch):
    """The registered brokers, as (id, city, storage)."""
    people = []

    async def find():
        return [{"_id": key, "full_name": f"Broker {key}", "location": city, "storage_capacity": storage}
                for key, city, storage in people]
    monkeypatch.setattr(user_store, "brokers", find)
    return people


def add_listings(region, crop, quantity, price, count=1):
    listing_store._write(listing_store._load() + [
        {"_id": f"{region}-{price}-{number}", "location": region.lower(), "crop_name": crop, "status": "available",
         "quantity_kg": quantity, "price_per_kg": price, "created_at": utc_now(), "expires_at": None, "interests": []}
        for number in range(count)])


def rank(region="Guntur", crop="tomato", quantity=5000, **options):
    return asyncio.run(ranking.rank_destinations(region, crop, quantity, "me", **{"top_n": 10, **options}))


def place(result, region):
    return next(item for item in result["destinations"] if item["region"] == region)


def test_the_order_is_the_money_left_after_all_costs(brokers):
    result = rank()
    assert result["source"]["oversupplied"] and result["urgency"]["score"] >= 7
    left = [item["money"]["money_left"] for item in result["destinations"]]
    assert left == sorted(left, reverse=True) and len(set(left)) > 1
    for item in result["destinations"]:
        parts = item["money"]
        assert parts["money_left"] == pytest.approx(
            parts["sale"] - parts["lost_weight"] - parts["commission"] - parts["truck"] - parts["handling"], abs=3)
        assert parts["gain"] == parts["money_left"] - result["home"]["money_left"]
        assert set(item["facts"]) == {"market", "reliability", "storage", "weather"} and all(item["facts"].values())


def test_the_whole_load_goes_to_the_best_place_or_stays(brokers):
    add_listings("Hyderabad", "tomato", 100, 90, count=3)
    result = rank(quantity=60_000, truck_type="large")
    assert result["suggestion"] == "Hyderabad" and "send 60,000 kg to Hyderabad" in result["message"]
    listing_store.STORE_PATH.unlink()
    add_listings("Guntur", "tomato", 100, 500, count=3)   # nobody pays more than home
    result = rank()
    assert result["suggestion"] is None and "sell at home" in result["message"]
    assert all(item["money"]["gain"] <= 0 for item in result["destinations"])


def test_big_city_is_not_oversupplied(brokers):
    result = rank("Hyderabad")
    assert not result["source"]["oversupplied"]
    assert "do not have to move it" in result["message"] and result["urgency"]["label"] == "WATCH"


def test_price_at_the_destination_changes_the_order(brokers):
    before = rank(top_n=30)
    add_listings("Hyderabad", "tomato", 100, 60, count=3)
    after = rank(top_n=30)
    assert after["destinations"][0]["region"] == "Hyderabad"
    assert place(after, "Hyderabad")["money"]["gain"] > place(before, "Hyderabad")["money"]["gain"]
    assert place(after, "Vijayawada")["money"] == place(before, "Vijayawada")["money"]


def test_two_listings_do_not_set_the_price(brokers):
    add_listings("Hyderabad", "tomato", 100, 100, count=2)
    assert place(rank(), "Hyderabad")["price"]["source"].startswith("Telangana price")


def test_brokers_are_shown_but_do_not_change_the_order(brokers):
    before = rank()
    brokers.append(("a", "Hyderabad", {"open_yard_kg": 9000}))  # of no use for tomatoes
    start = utc_now() - datetime.timedelta(days=30)
    shipment_store._write([
        {"_id": str(number), "sender_id": "x", "receiver_id": "a", "status": "cancelled", "crop": "tomato",
         "cancelled_by": "a", "expired": False, "ratings": [], "created_at": start, "accepted_at": start,
         "destination_region": "hyderabad", "quantity_kg": 1} for number in range(6)])
    after = rank()
    assert [item["region"] for item in after["destinations"]] == [item["region"] for item in before["destinations"]]
    facts = place(after, "Hyderabad")["facts"]
    assert "0 of 6 shipments" in facts["reliability"] and "0 kg of cold storage" in facts["storage"]
    assert place(after, "Hyderabad")["brokers"][0]["reliability"] < 65


def test_best_broker_is_first_and_never_yourself(brokers):
    brokers += [("me", "Hyderabad", {"cold_storage_kg": 99999}), ("a", "Hyderabad", {"dry_storage_kg": 1}),
                ("b", "hyderabad, Telangana", {"cold_storage_kg": 9000}), ("c", "Satara", None)]
    assert [person["id"] for person in place(rank(), "Hyderabad")["brokers"]] == ["b", "a"]


def test_no_broker_is_said_openly(brokers):
    assert place(rank(), "Hyderabad")["facts"]["reliability"] == "No broker is registered here."


def shipment_to(region, kilograms, days_ago=0):
    return {"_id": "1", "sender_id": "x", "receiver_id": None, "crop": "tomato", "status": "in_transit",
            "destination_region": region, "quantity_kg": kilograms, "ratings": [], "cancelled_by": None,
            "expired": False, "accepted_at": None, "created_at": utc_now() - datetime.timedelta(days=days_ago)}


def test_listings_and_shipments_fill_a_market(brokers):
    need = daily_need("Vijayawada", "tomato")["threshold_kg"]
    add_listings("Vijayawada", "tomato", need * 0.5, 10)
    shipment_store._write([shipment_to("vijayawada", need * 0.3)])
    item = place(rank(top_n=30), "Vijayawada")
    assert item["saturation"] == "HIGH" and item["listed_kg"] == pytest.approx(need * 0.5)
    assert item["incoming_kg"] == pytest.approx(need * 0.3)
    shipment_store._write([shipment_to("vijayawada", need * 0.3, days_ago=20)])
    assert place(rank(top_n=30), "Vijayawada")["incoming_kg"] == 0


def test_a_full_market_stays_with_a_warning(brokers):
    """Need is only an estimate, so it warns and does not decide."""
    need = daily_need("Vijayawada", "tomato")["threshold_kg"]
    assert place(rank(quantity=need * 0.5, top_n=30), "Vijayawada")["warning"] is None
    add_listings("Vijayawada", "tomato", need * 1.2, 10)
    full = place(rank(quantity=need * 0.5, top_n=30), "Vijayawada")
    assert "1.7 times" in full["warning"] and full["saturation"] == "HIGH"


def test_far_places_are_excluded(brokers):
    result = rank()
    far = {item["region"]: item for item in result["excluded"]}
    assert far["Delhi"]["too_far"] and "more than 500 km" in far["Delhi"]["reason"]
    assert all(item["distance_km"] <= 500 for item in result["destinations"])


def test_critical_weather_excludes_only_perishable_crops(brokers, fake_weather):
    for step in fake_weather.steps[:8]:
        step["rain"] = {"3h": 5}
    tomatoes, rice = rank(), rank(crop="rice", quantity=60_000)
    assert tomatoes["destinations"] == []
    assert any("Critical weather" in item["reason"] for item in tomatoes["excluded"])
    assert rice["destinations"] and rice["destinations"][0]["weather"]["level"] == "CRITICAL"


@pytest.mark.parametrize("distance, weather, crop, excluded", [
    (500, "HIGH", "tomato", False), (500.1, None, "rice", True),
    (10, "CRITICAL", "tomato", True), (10, "CRITICAL", "onion", False)])
def test_exclusion_limits(distance, weather, crop, excluded):
    assert bool(ranking.exclusion(distance, weather, crop)) is excluded


def test_weather_requests_stay_within_the_free_limit(brokers, fake_weather):
    rank()
    first = len(fake_weather.requests)
    assert first <= 2 * ranking.WEATHER_CHECKS + 1
    rank()
    assert len(fake_weather.requests) == first


@pytest.mark.parametrize("crop, truck, kilograms", [("onion", "medium", 10_000), ("tomato", "small", 2_500), ("rice", "large", 50_000)])
def test_the_account_is_the_tested_formula(crop, truck, kilograms):
    assert truck == cheapest_truck(kilograms)
    costs = costs_for(crop)
    away, home = account(22, kilograms, 300, truck, costs), account(20, kilograms, costs=costs)
    per_100kg = 100 / kilograms
    assert home["money_left"] * per_100kg == pytest.approx(net_at_home(2000, 0, costs), abs=0.1)
    assert away["money_left"] * per_100kg == pytest.approx(net_if_sent(2200, 300, kilograms, 0, costs), abs=0.1)
    assert home["truck"] == home["handling"] == 0


def test_onions_use_exactly_the_values_of_the_price_test():
    assert costs_for("onion") == Costs() and costs_for("tomato").road_loss_per_day > costs_for("rice").road_loss_per_day


def test_the_broker_can_change_the_costs(brokers, client, broker):
    usual, own = rank(top_n=30), rank(commission=0.0, handling_per_100kg=0.0, top_n=30)
    assert usual["costs"]["commission_percent"] == 7 and own["costs"]["commission_percent"] == 0
    for region in ("Hyderabad", "Vijayawada"):
        assert place(own, region)["money"]["commission"] == place(own, region)["money"]["handling"] == 0
        assert place(own, region)["money"]["money_left"] > place(usual, region)["money"]["money_left"]
    reply = client.get("/market/demand/analysis/Guntur/tomato/5000?commission_percent=4&handling_per_100kg=0", headers=broker["headers"])
    assert reply.status_code == 200 and reply.json()["costs"]["commission_percent"] == 4
    assert reply.json()["costs"]["handling_per_100kg"] == 0


def test_profit_on_what_was_paid(brokers):
    result = rank(bought_at=11)
    best = result["destinations"][0]["money"]
    assert best["profit_after_purchase"] == best["money_left"] - 55_000
    assert result["home"]["profit_after_purchase"] == result["home"]["money_left"] - 55_000


def test_history_leaves_out_today(brokers):
    today = india_today()
    days = [{"region": "guntur", "crop": "tomato", "date": f"{today - datetime.timedelta(days=ago)}T00:00:00",
             "total_supply_kg": amount, "listing_count": 1, "recorded_at": ""}
            for ago, amount in enumerate([99999, 3000, 3000, 3000, 1000, 1000, 1000, 1000])]
    supply_history_service.STORE_PATH.write_text(json.dumps(days))
    source = rank()["source"]
    assert source["z"]["days"] == 7 and source["z"]["average_kg"] == pytest.approx(13000 / 7, abs=0.01)
    assert source["trend"] == "rapidly_increasing" and source["days_over"] == 3
    assert source["supply_kg"] == 5000


def test_analysis_checks_its_input(client, broker):
    for path in ("rice/0", "rice/-5", "rice/nan", "rice/900000", "rice/500?truck_type=plane", "rice/500?bought_at=-1",
                 "rice/500?commission_percent=31", "rice/500?handling_per_100kg=-1"):
        reply = client.get(f"/market/demand/analysis/Guntur/{path}", headers=broker["headers"])
        assert reply.status_code == 422, path
