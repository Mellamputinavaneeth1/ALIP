"""
Main crop recommendation (Module 2): a Random Forest over seven inputs.

The model is trained by scripts/train_crop_model.py, which also writes
crop_model_info.json with the test results and the range of each input.
"""

import datetime
import json
import os

import joblib
import numpy as np
import pandas as pd
import shap

from data.crop_agronomy import get_crop_agronomy, grows_in_season
from services.crop_inputs import find_place, get_climate, get_soil
from services.weather_service import get_weather

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
TOP_N = 3

FEATURE_LABELS = {
    "N": "Nitrogen (N)",
    "P": "Phosphorous (P)",
    "K": "Potassium (K)",
    "temperature": "Temperature",
    "humidity": "Humidity",
    "ph": "Soil pH",
    "rainfall": "Rainfall",
}

CROP_INFO = {
    "rice": "Best grown in monsoon. Needs waterlogged conditions.",
    "maize": "Versatile crop for moderate climates. Good for Kharif season.",
    "chickpea": "Cool, dry climate crop. Best for Rabi season.",
    "kidneybeans": "Needs warm temperature and moderate rainfall.",
    "pigeonpeas": "Drought resistant. Suitable for tropical climates.",
    "mothbeans": "Highly drought tolerant. Best for arid regions.",
    "mungbean": "Warm humid conditions. Good for Kharif season.",
    "blackgram": "Tropical and subtropical climate crop.",
    "lentil": "Cool dry conditions. Best for Rabi season.",
    "pomegranate": "Semi-arid conditions with hot summers.",
    "banana": "High humidity and warmth needed year round.",
    "mango": "Tropical climate with dry winters.",
    "grapes": "Warm dry climate with cool nights.",
    "watermelon": "Warm temperature and sandy loam soil.",
    "muskmelon": "Warm dry climate. Best for Zaid season.",
    "apple": "Cold winters and mild summers required.",
    "orange": "Subtropical climate preferred.",
    "papaya": "Warm humid conditions year round.",
    "coconut": "Tropical coastal areas.",
    "cotton": "Warm temperature and moderate rainfall.",
    "jute": "Warm humid conditions.",
    "coffee": "Tropical highlands with moderate rainfall.",
}

crop_model = joblib.load(os.path.join(DATA_DIR, "crop_model.pkl"))
label_encoder = joblib.load(os.path.join(DATA_DIR, "label_encoder.pkl"))
with open(os.path.join(DATA_DIR, "crop_model_info.json"), encoding="utf-8") as _file:
    MODEL_INFO = json.load(_file)
_explainer = shap.TreeExplainer(crop_model)


def current_season(today: datetime.date) -> str:
    if 6 <= today.month <= 10:
        return "kharif"
    return "zaid" if today.month in (4, 5) else "rabi"


def _explain(row: pd.DataFrame, class_index: int) -> dict:
    """The three inputs that most affected the probability of one crop."""
    effects = _explainer.shap_values(row)[0][:, class_index]
    sizes = np.abs(effects)
    shares = sizes / (sizes.sum() or 1.0) * 100

    factors = []
    for i in np.argsort(sizes)[::-1][:3]:
        share = float(shares[i])
        impact = "Very High" if share >= 30 else "High" if share >= 20 else "Medium" if share >= 10 else "Low"
        factors.append({
            "feature": FEATURE_LABELS[FEATURES[i]],
            "feature_key": FEATURES[i],
            "raw_value": round(float(row.iloc[0, i]), 2),
            "shap_score": round(float(effects[i]), 4),
            "supports": bool(effects[i] > 0),
            "bar_pct": round(share),
            "impact": impact,
        })
    return {"crop": label_encoder.classes_[class_index], "top_factors": factors}


def _predict(values: list[float], season: str) -> dict:
    """The parts of the reply that are the same for location and manual input."""
    row = pd.DataFrame([values], columns=FEATURES)
    probabilities = crop_model.predict_proba(row)[0]
    best = np.argsort(-probabilities, kind="stable")[:TOP_N]

    recommendations = []
    for i in best:
        crop = str(label_encoder.classes_[crop_model.classes_[i]])
        agronomy = get_crop_agronomy(crop)
        in_season = grows_in_season(crop, season)
        recommendations.append({
            "crop": crop,
            "confidence": round(float(probabilities[i]) * 100, 2),
            "description": CROP_INFO[crop],
            "in_season": in_season,
            "season_note": None if in_season else (
                f"Not usually grown in {season.title()}. Usual season: {agronomy['season']}."
            ),
            "agronomy": agronomy,
        })

    return {
        "success": True,
        "season": season,
        "top_recommendation": recommendations[0]["crop"],
        "confidence": recommendations[0]["confidence"],
        "confidence_type": "model_probability",
        "recommendations": recommendations,
        "shap_explanation": _explain(row, int(best[0])),
        "weather_inputs": dict(zip(["temperature", "humidity", "rainfall"], [values[3], values[4], values[6]])),
        "soil_summary": dict(zip(["nitrogen", "phosphorous", "potassium", "ph"], [*values[:3], values[5]])),
    }


def _low_probability_notice(result: dict) -> list[str]:
    if result["confidence"] >= 50:
        return []
    return [f"No crop is a clear match: the best has a model probability of only {result['confidence']:.0f}%."]


async def recommend_crop(location: str, season: str) -> dict:
    """Uses regional soil values, typical rainfall and today's weather."""
    place = find_place(location)
    soil = get_soil(place)
    climate = get_climate(place, season)
    notices = []

    if soil["match"] == "state":
        notices.append(f"Soil values are the average for {soil['matched_name'].title()}, not for {place.label}."
                       if place.name else f"Soil values are the average for {soil['matched_name'].title()}.")
    elif soil["match"] == "default":
        notices.append(f"No soil data for {place.label}. General values were used, so this result is only a rough "
                       "guide. Use the Soil Test tab if you have your own values.")
    notices.append("Soil and rainfall are regional estimates, not measurements from your field.")

    weather = await get_weather(f"{place.label}, {place.state.title()}" if place.name and place.state else place.label)
    if weather["success"]:
        temperature = float(weather["weather"]["temperature"])
        humidity = float(weather["weather"]["humidity"])
        weather_source = "openweathermap"
        if season != current_season(datetime.date.today()):
            notices.append(f"Temperature and humidity are today's values, which can differ from the "
                           f"{season.title()} season.")
    else:
        temperature, humidity = climate["temperature"], climate["humidity"]
        weather_source = "seasonal_average"
        notices.append("Live weather is unavailable. Typical temperature and humidity for the season were used.")

    result = _predict(
        [soil["N"], soil["P"], soil["K"], temperature, humidity, soil["ph"], climate["rainfall"]], season
    )
    return {
        **result,
        "location": location,
        "input_mode": "auto",
        "weather_source": weather_source,
        "soil_match": soil["match"],
        "soil_type": soil["soil_type"],
        "climate_match": climate["match"],
        "climate_zone": climate["zone"],
        "notices": notices + _low_probability_notice(result),
    }


async def recommend_crop_manual(
    nitrogen: float, phosphorous: float, potassium: float, temperature: float,
    humidity: float, ph: float, rainfall: float, season: str = "kharif", location: str = "",
) -> dict:
    """Uses values from the farmer's own soil test."""
    values = [nitrogen, phosphorous, potassium, temperature, humidity, ph, rainfall]
    notices = []
    for feature, value in zip(FEATURES, values):
        low, high = MODEL_INFO["input_ranges"][feature]
        if not low <= value <= high:
            notices.append(f"{FEATURE_LABELS[feature]} {value:g} is outside the values the model learned from "
                           f"({low:g} to {high:g}), so this result is less reliable.")

    result = _predict(values, season)
    return {
        **result,
        "location": location or "Custom Input",
        "input_mode": "manual",
        "weather_source": "manual",
        "soil_match": "manual",
        "soil_type": "Custom (Manual Input)",
        "notices": notices + _low_probability_notice(result),
    }
