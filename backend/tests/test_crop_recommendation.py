"""Module 2: crop recommendation."""

import datetime

import numpy as np
import pytest

from data.crop_agronomy import CROP_AGRONOMY, CROP_SEASONS
from data.market_info import SUPPORT_PRICE
from data.regions import REGIONS
from services.crop_inputs import find_place, get_climate, get_soil
from services.crop_service import CROP_INFO, MODEL_INFO, crop_model, current_season, label_encoder

SOIL_TEST = {
    "nitrogen": 90, "phosphorous": 42, "potassium": 43, "temperature": 21,
    "humidity": 82, "ph": 6.5, "rainfall": 203, "season": "kharif",
}


@pytest.fixture
def recommend(client, farmer):
    def post(path="", **body):
        return client.post(f"/crop/recommend{path}", json=body, headers=farmer["headers"])
    return post


# ── Locations ─────────────────────────────────────────────────────────────────

def test_patna_does_not_use_visakhapatnams_soil():
    patna, vizag = get_soil(find_place("Patna")), get_soil(find_place("Visakhapatnam"))
    assert (vizag["match"], vizag["matched_name"]) == ("exact", "visakhapatnam")
    assert (patna["match"], patna["matched_name"]) == ("default", "default")


@pytest.mark.parametrize("region", REGIONS)
def test_every_region_resolves(region):
    place = find_place(region)
    assert (place.label, place.state) == (region, REGIONS[region]["state"].lower())
    assert get_soil(place)["match"] in ("exact", "state", "default")
    assert get_climate(place, "kharif")["match"] in ("exact", "state")


@pytest.mark.parametrize("text, name, state, soil_match", [
    ("hyderabad", "hyderabad", "telangana", "exact"),
    ("Bengaluru", "bangalore", "karnataka", "exact"),
    ("Guntur", "guntur", "andhra pradesh", "state"),
    ("Guntur, Andhra Pradesh", "guntur", "andhra pradesh", "state"),
    ("Satara", "satara", "maharashtra", "state"),
    ("Punjab", None, "punjab", "state"),
    ("Aurangabad", "aurangabad", "maharashtra", "state"),
    ("Aurangabad, Bihar", "aurangabad", "bihar", "default"),
    ("Pat", "pat", None, "default"),
    ("default", "default", None, "default"),
])
def test_match_levels(text, name, state, soil_match):
    place = find_place(text)
    assert (place.name, place.state, get_soil(place)["match"]) == (name, state, soil_match)


# ── Recommendation by location ────────────────────────────────────────────────

@pytest.mark.parametrize("season", ["kharif", "rabi", "zaid"])
def test_three_crops_in_order_of_probability(recommend, fake_weather, season):
    result = recommend(location="Hyderabad", season=season).json()
    probabilities = [crop["confidence"] for crop in result["recommendations"]]
    assert len({crop["crop"] for crop in result["recommendations"]}) == 3
    assert probabilities == sorted(probabilities, reverse=True)
    assert result["confidence_type"] == "model_probability"
    assert result["weather_source"] == "openweathermap"
    assert result["weather_inputs"]["temperature"] == 27.0


def test_weather_failure_still_gives_a_result_with_a_notice(recommend):
    reply = recommend(location="Hyderabad", season="rabi")
    result = reply.json()
    assert reply.status_code == 200 and len(result["recommendations"]) == 3
    assert result["weather_source"] == "seasonal_average"
    assert any("Live weather is unavailable" in notice for notice in result["notices"])


@pytest.mark.parametrize("location, text", [
    ("Hyderabad", "regional estimates"),
    ("Guntur", "average for Andhra Pradesh"),
    ("Patna", "No soil data for Patna"),
])
def test_estimates_are_announced(recommend, location, text):
    notices = recommend(location=location, season="kharif").json()["notices"]
    assert any(text in notice for notice in notices)


@pytest.mark.parametrize("month, season", [(1, "rabi"), (4, "zaid"), (5, "zaid"), (6, "kharif"), (10, "kharif"), (11, "rabi")])
def test_current_season(month, season):
    assert current_season(datetime.date(2026, month, 15)) == season


# ── Seasons ───────────────────────────────────────────────────────────────────

def test_out_of_season_crops_are_flagged(recommend):
    crops = recommend("/manual", **{**SOIL_TEST, "season": "rabi"}).json()["recommendations"]
    assert crops[0]["crop"] == "rice" and crops[0]["in_season"] is False
    assert "Not usually grown in Rabi" in crops[0]["season_note"]

    crops = recommend("/manual", **SOIL_TEST).json()["recommendations"]
    assert crops[0]["in_season"] is True and crops[0]["season_note"] is None


@pytest.mark.parametrize("path, body", [
    ("", {"location": "Hyderabad"}), ("/manual", SOIL_TEST), ("/regional", {"location": "Guntur"}),
])
def test_unknown_season_is_rejected(recommend, path, body):
    assert recommend(path, **{**body, "season": "summer"}).status_code == 422


def test_season_ignores_capitals(recommend):
    assert recommend(location="Hyderabad", season="Kharif").json()["season"] == "kharif"


# ── Soil test values ──────────────────────────────────────────────────────────

@pytest.mark.parametrize("field, value", [
    ("ph", 14.1), ("ph", -1), ("humidity", 101), ("nitrogen", -5),
    ("temperature", 80), ("rainfall", -1), ("potassium", None), ("ph", "abc"),
])
def test_impossible_values_are_rejected(recommend, field, value):
    assert recommend("/manual", **{**SOIL_TEST, field: value}).status_code == 422


def test_unusual_values_give_a_notice(recommend):
    assert recommend("/manual", **SOIL_TEST).json()["notices"] == []
    notices = recommend("/manual", **{**SOIL_TEST, "rainfall": 900}).json()["notices"]
    assert any("Rainfall 900 is outside" in notice for notice in notices)


@pytest.mark.parametrize("location", ["", " ", "a"])
def test_location_is_required(recommend, location):
    assert recommend(location=location, season="kharif").status_code == 422


def test_explanation_is_about_the_top_crop(recommend):
    result = recommend("/manual", **SOIL_TEST).json()
    assert result["shap_explanation"]["crop"] == result["top_recommendation"]
    assert len(result["shap_explanation"]["top_factors"]) == 3
    # The values are typical for rice, so its main factors must support it.
    assert all(factor["supports"] for factor in result["shap_explanation"]["top_factors"])


# ── Model ─────────────────────────────────────────────────────────────────────

def test_model_has_the_documented_settings():
    assert (crop_model.n_estimators, crop_model.max_depth, crop_model.random_state) == (100, 10, 42)
    assert MODEL_INFO["split"] == {"test_size": 0.2, "random_state": 42}
    assert set(label_encoder.classes_) == set(CROP_INFO) == set(CROP_SEASONS)


def test_training_script_reproduces_the_saved_model():
    from scripts.train_crop_model import DATA_DIR as data_dir, FEATURES, train
    import pandas as pd

    model, encoder, info = train()
    assert info == MODEL_INFO
    rows = pd.read_csv(data_dir / "Crop_recommendation.csv")[FEATURES]
    assert np.allclose(model.predict_proba(rows), crop_model.predict_proba(rows))


def test_saved_results_match_the_confusion_matrix():
    matrix = np.array(MODEL_INFO["confusion_matrix"]["rows_actual_columns_predicted"])
    assert matrix.shape == (22, 22) and matrix.sum() == MODEL_INFO["rows"]["test"] == 440
    assert round(matrix.trace() / matrix.sum(), 4) == MODEL_INFO["test_results"]["accuracy"]


# ── Regional extra ────────────────────────────────────────────────────────────

def test_regional_ranking_uses_the_districts_own_history(recommend):
    guntur = recommend("/regional", location="Guntur", season="kharif").json()
    ludhiana = recommend("/regional", location="Ludhiana", season="rabi").json()
    assert guntur["district_id"] == "AND_GUNTUR"
    assert {crop["crop"] for crop in guntur["recommendations"][:2]} == {"rice", "cotton"}
    assert ludhiana["recommendations"][0]["crop"] == "wheat"
    assert guntur["recommendations"][0]["prior_score"] == 1.0


def test_crops_that_score_zero_are_not_recommended(recommend):
    crops = recommend("/regional", location="Ludhiana", season="rabi").json()["recommendations"]
    assert crops and all(crop["hybrid_rank_score"] > 0 for crop in crops)


def test_a_main_local_crop_is_kept_outside_its_usual_season(recommend):
    crops = recommend("/regional", location="Warangal", season="rabi").json()["recommendations"]
    rice = next(crop for crop in crops if crop["crop"] == "rice")
    assert rice["guardrail_status"] == "flagged"


def test_regional_states_its_limits(recommend):
    result = recommend("/regional", location="Guntur", season="kharif").json()
    assert any("0.913" in limit and "0.908" in limit for limit in result["limits"])


@pytest.mark.parametrize("location, district, state", [
    ("Visakhapatnam", "Visakhapatanam", "Andhra Pradesh"),
    ("Machilipatnam", "Krishna", "Andhra Pradesh"),
    ("Aurangabad", "Aurangabad", "Maharashtra"),
    ("Aurangabad, Bihar", "Aurangabad", "Bihar"),
])
def test_regional_finds_the_right_district(recommend, location, district, state):
    result = recommend("/regional", location=location, season="kharif").json()
    assert (result["district"], result["state"]) == (district, state)


def test_every_district_alias_points_to_a_real_district():
    from services.district_service import DISTRICT_ALIASES, find_district
    assert [alias for alias in DISTRICT_ALIASES if not find_district(alias)] == []


def test_unknown_district_gets_suggestions_not_a_guess(recommend):
    reply = recommend("/regional", location="Gunturr", season="kharif")
    assert reply.status_code == 404 and "Did you mean Guntur?" in reply.json()["detail"]
    assert recommend("/regional", location="Pat", season="kharif").status_code == 404


def test_measured_ph_keeps_the_regional_value_too(recommend):
    context = recommend("/regional", location="Guntur", season="kharif", measured_ph=5.0).json()["context"]
    assert context["soil_ph"] == 5.0 and context["regional_ph"] != 5.0


def test_supported_districts_are_listed(client, farmer):
    reply = client.get("/crop/districts", headers=farmer["headers"]).json()
    assert reply["count"] == len(reply["districts"]) > 200
    one = client.get("/crop/district/AND_GUNTUR", headers=farmer["headers"])
    assert one.status_code == 200


def test_a_district_in_every_state_gives_an_answer_or_a_clear_reason():
    import asyncio
    from services.district_service import list_supported_districts
    from services.regional_crop_service import recommend_regional

    # One district per state is enough here: the full list takes minutes.
    by_state = {district["state"]: district for district in list_supported_districts()}
    for district in by_state.values():
        for season in ("kharif", "rabi"):
            result = asyncio.run(recommend_regional(
                location=f"{district['district_name']}, {district['state']}", season=season
            ))
            assert result["success"] or result["error"]

def test_support_prices_are_the_same_as_on_the_sell_form():
    shared = {crop: price for crop, price in SUPPORT_PRICE.items() if crop in CROP_AGRONOMY}
    assert shared and shared == {crop: CROP_AGRONOMY[crop]["msp_per_qtl"] for crop in shared}


@pytest.mark.parametrize("crop", ["mothbeans", "kidneybeans", "muskmelon"])
def test_no_support_price_is_invented(crop):
    assert CROP_AGRONOMY[crop]["msp_per_qtl"] == "Market-linked"
