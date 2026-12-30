"""
Regional crop ranking: an extra beside the main Random Forest recommendation.

    score = alpha * model probability + (1 - alpha) * district history

District history is the share of recorded years in which the crop covered at
least 10% of the district's farmland that season. With alpha = 0.2 the history
decides most of the ranking, so this shows what is usually grown in a
district. It does not predict yield or profit.
"""

import functools
import json
import logging
import os

import pandas as pd

from services.district_service import resolve_district, suggest_districts
from services.explanation_service import generate_reasons
from services.guardrail_service import calculate_confidence_band, rank_and_top3
from services.lookup_service import get_district_features
from services.prediction_service import build_vector, load_model, score_candidate_crops

logger = logging.getLogger("uvicorn.error")

MODELS_DIR = os.path.join(os.path.dirname(__file__), "..", "models")
SEASONS = ("kharif", "rabi")

LIMITS = [
    "Based on crop records up to 2014, so recent changes are not included.",
    "Soil and irrigation values are state averages, not measurements from your field.",
    "On 2014 records it scored 0.913 (NDCG@3), against 0.908 for simply listing each "
    "district's usual crops. The model itself adds little.",
]


@functools.lru_cache(maxsize=1)
def _load_config() -> dict:
    with open(os.path.join(MODELS_DIR, "hybrid_config.json"), encoding="utf-8") as file:
        return json.load(file)


@functools.lru_cache(maxsize=1)
def _load_history() -> dict:
    table = pd.read_parquet(os.path.join(MODELS_DIR, "district_season_prior.parquet"))
    return {
        (row.district_id, row.season, row.crop): float(row.prior_prob)
        for row in table.itertuples(index=False)
    }


def _failure(message: str) -> dict:
    return {"success": False, "error": message, "abstain": True}


async def recommend_regional(
    location: str = None,
    latitude: float = None,
    longitude: float = None,
    season: str = "kharif",
    measured_ph: float = None,
) -> dict:
    if season not in SEASONS:
        return _failure("The regional model covers only Kharif and Rabi.")

    district = resolve_district(location=location, lat=latitude, lon=longitude)
    if not district["found"]:
        close = suggest_districts(location or "")
        hint = f" Did you mean {' or '.join(close)}?" if close else ""
        return _failure(f"District not found: {location or 'these coordinates'} has no farm records here.{hint}")

    name = district["district_name"]
    features = get_district_features(district, season, measured_ph)
    if not features:
        return _failure(f"Season not found: {name} has no {season.title()} records.")

    history = _load_history()
    has_history = any(key[0] == district["district_id"] and key[1] == season for key in history)
    if not has_history:
        return _failure(f"History not found: {name} has no crop history for {season.title()}.")

    # ── Score every crop ──────────────────────────────────────────────────────
    config = _load_config()
    alpha = float(config["alpha"])
    ranked = []
    for item in score_candidate_crops(features):
        past_share = history.get((district["district_id"], season, item["crop"]), 0.0)
        ranked.append({
            "crop": item["crop"],
            "score": round(alpha * item["score"] + (1 - alpha) * past_share, 4),
            "raw_probability": item["raw_probability"],
            "ml_probability": item["score"],
            "prior_probability": round(past_share, 4),
        })
    ranked.sort(key=lambda item: item["score"], reverse=True)

    # ── Remove or flag crops that do not fit ──────────────────────────────────
    top3, flags, abstain, abstain_reason = rank_and_top3(ranked, features, season)
    excluded = {flag["crop"]: flag["reason"] for flag in flags if flag["action"] == "exclude"}
    for item in ranked:
        item["excluded_reason"] = excluded.get(item["crop"])
        item["confidence_band"] = calculate_confidence_band(item["score"])
    all_candidates = sorted(ranked, key=lambda item: item["excluded_reason"] is not None)

    model, _ = load_model()
    recommendations = [
        {
            "rank": rank,
            "crop": item["crop"],
            "ml_probability": item["ml_probability"],
            "prior_score": item["prior_probability"],
            "hybrid_rank_score": item["score"],
            "confidence_band": "low" if abstain else item["confidence_band"],
            "guardrail_status": item["guardrail_status"],
            "guardrail_warnings": item["guardrail_warnings"],
            "history_note": (
                f"A main crop here in {item['prior_probability']:.0%} of recorded {season.title()} seasons"
            ),
            "reasons": generate_reasons(model, build_vector(features, item["crop"]), top_n=3),
        }
        # A crop that scores zero is no recommendation, so there can be fewer than three.
        for rank, item in enumerate((item for item in top3 if item["score"] > 0), start=1)
    ]

    return {
        "success": True,
        "district": name,
        "district_id": district["district_id"],
        "state": district["state"],
        "match_method": district["method"],
        "season": season,
        "model_version": config["model_version"],
        "limits": LIMITS,
        "provenance": {
            "crop_data": {"source": "Kaggle Crop Production in India (DES)", "version": "2023-kaggle-upload"},
            "climate": {
                "source": features["climate_source"],
                "resolution": features["climate_resolution"],
                "window": "10-year average",
            },
            "soil": {
                "source": features["soil_source"],
                "resolution": features["soil_resolution"],
                "fallback": features["soil_is_fallback"],
            },
            "irrigation": {
                "source": features["irrigation_source"],
                "resolution": features["irrigation_resolution"],
            },
            "model_version": config["model_version"],
            "hybrid_alpha": alpha,
        },
        "data_quality": features["data_quality_score"],
        "ph_source": features["ph_source"],
        "recommendations": recommendations,
        "all_candidates": all_candidates,
        "flags": flags,
        "abstain": abstain,
        "abstain_reason": abstain_reason if abstain else None,
        "context": {
            "temp_mean": features["temp_mean"],
            "rainfall_total": features["rainfall_total"],
            "rainfall_variability": features["rainfall_variability"],
            "soil_ph": features["soil_ph"],
            "regional_ph": features["regional_ph"],
            "soil_oc": features["soil_oc"],
            "soil_clay": features["soil_clay"],
            "soil_cec": features["soil_cec"],
            "irrigated_share": features["lagged_irrigated_share"],
        },
    }
