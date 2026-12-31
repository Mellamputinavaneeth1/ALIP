"""
Connects the weather to crop diseases: which diseases the weather favours, and
what to do about diseases the farmer has already found.

The weather ranges are general guidance and have not been checked for a region.
"""

import datetime

# The first matching rule is used, so the most serious ones come first.
CROP_DISEASE_RULES = {
    "tomato": [
        {
            "humidity_min": 85, "humidity_max": 100,
            "temp_min": 15, "temp_max": 25,
            "risk": "HIGH",
            "disease": "Late Blight",
            "reason": "Cool weather with very humid air is ideal for late blight to spread.",
            "action": "Get advice from an expert the same day. Stop overhead watering."
        },
        {
            "humidity_min": 80, "humidity_max": 100,
            "temp_min": 24, "temp_max": 32,
            "risk": "HIGH",
            "disease": "Early Blight & Septoria Leaf Spot",
            "reason": "Warm, humid weather helps these leaf spots spread faster.",
            "action": "Remove affected lower leaves. Ask an expert which product is approved before you spray."
        },
        {
            "humidity_min": 70, "humidity_max": 84,
            "temp_min": 18, "temp_max": 28,
            "risk": "MEDIUM",
            "disease": "Leaf Mold",
            "reason": "Humid air helps this mould grow on the underside of the leaves.",
            "action": "Let in more air and check under the leaves. Ask an expert if it gets worse."
        },
        {
            "humidity_min": 0, "humidity_max": 60,
            "temp_min": 30, "temp_max": 45,
            "risk": "MEDIUM",
            "disease": "Spider Mites & Whitefly",
            "reason": "Hot, dry weather brings more of these pests.",
            "action": "Look for mites under the leaves and rinse them off with water. Ask an expert which product is approved before you spray."
        },
    ],
    "potato": [
        {
            "humidity_min": 85, "humidity_max": 100,
            "temp_min": 10, "temp_max": 22,
            "risk": "HIGH",
            "disease": "Late Blight",
            "reason": "Cool, humid weather is ideal for late blight to spread.",
            "action": "Get advice from an expert the same day. Stop overhead watering."
        },
        {
            "humidity_min": 75, "humidity_max": 100,
            "temp_min": 20, "temp_max": 29,
            "risk": "HIGH",
            "disease": "Early Blight",
            "reason": "Warm, humid weather helps early blight spread faster on the leaves.",
            "action": "Avoid overhead watering. Ask an expert which product is approved before you spray."
        },
        {
            "humidity_min": 70, "humidity_max": 84,
            "temp_min": 15, "temp_max": 28,
            "risk": "MEDIUM",
            "disease": "Early Blight",
            "reason": "This weather can help early blight. Check the plants every week.",
            "action": "Look for brown spots with rings. Ask an expert which product is approved before you spray."
        },
    ],
    "corn": [
        {
            "humidity_min": 80, "humidity_max": 100,
            "temp_min": 20, "temp_max": 30,
            "risk": "HIGH",
            "disease": "Common Rust & Northern Leaf Blight",
            "reason": "Warm, humid weather helps these fungi spread quickly.",
            "action": "Check the lower leaves of more plants. Ask an expert which product is approved before you spray."
        },
        {
            "humidity_min": 80, "humidity_max": 100,
            "temp_min": 25, "temp_max": 35,
            "risk": "MEDIUM",
            "disease": "Gray Leaf Spot",
            "reason": "Humid air and warm nights keep the leaves wet for long, which helps this fungus.",
            "action": "We found no approved product for this disease on corn. Ask an expert first."
        },
    ],
    "pepper": [
        {
            "humidity_min": 85, "humidity_max": 100,
            "temp_min": 20, "temp_max": 30,
            "risk": "HIGH",
            "disease": "Bacterial Spot",
            "reason": "Warm, humid weather helps these bacteria spread quickly.",
            "action": "Avoid overhead watering and do not work among wet plants. We found no approved product for this disease on pepper."
        },
        {
            "humidity_min": 70, "humidity_max": 84,
            "temp_min": 24, "temp_max": 35,
            "risk": "MEDIUM",
            "disease": "Anthracnose",
            "reason": "Warm, humid weather helps this fruit rot.",
            "action": "Remove affected fruit. Ask an expert which product is approved before you spray."
        },
    ],
}

SUPPORTED_CROPS = list(CROP_DISEASE_RULES)


def crop_disease_risk(temp: float, humidity: float, crops: list[str] | None = None) -> dict:
    """Risk for each crop. This says what the weather favours, not what is there."""
    result = {}
    for crop in [c for c in (crops or SUPPORTED_CROPS) if c in CROP_DISEASE_RULES]:
        rule = next((
            r for r in CROP_DISEASE_RULES[crop]
            if r["humidity_min"] <= humidity <= r["humidity_max"] and r["temp_min"] <= temp <= r["temp_max"]
        ), None)
        if rule:
            result[crop] = {
                "risk": rule["risk"], "disease_watch": rule["disease"], "reason": rule["reason"],
                "action": f"Check the plants first. If you find symptoms: {rule['action']}", "confirmed": False,
            }
        else:
            result[crop] = {
                "risk": "LOW", "disease_watch": None,
                "reason": f"{temp:.0f} °C and {humidity:.0f}% humidity do not help the diseases checked here.",
                "action": "Keep checking the plants regularly.", "confirmed": False,
            }
    return result


_ASK_FIRST = "Before you spray, ask an expert to confirm the disease and which product is approved"

# (words in the disease name, spraying, watering, field hygiene). Product names are only
# in disease_guide.py, where each one was checked in the government list.
_CARE = (
    (("late blight",), "Get advice for late blight from an expert today",
     "Stop overhead watering and avoid wet soil.",
     "Remove and bury badly affected leaves while they are dry. Clean your tools."),
    (("early blight",), _ASK_FIRST,
     "Water at the base of the plants, early in the morning.",
     "Remove the lowest leaves so that soil does not splash onto them."),
    (("virus",), "",
     "Water at the base of the plants.",
     "Remove sick plants early. Wash your hands and tools."),
    (("mites",), "First rinse the mites off with water. Ask an expert which product is approved for mites",
     "Do not let the plants get too dry.",
     "Look for webs and tiny moving dots under the leaves."),
    (("bacterial",), "No product cures this disease. Ask an expert what is allowed",
     "Stop overhead watering. Water on leaves spreads the bacteria.",
     "Do not prune, tie or harvest while the plants are wet."),
    (("rust", "blight"), _ASK_FIRST,
     "Keep drainage channels clear of standing water.",
     "Check the middle leaves every day."),
    ((), _ASK_FIRST,
     "Water at the base of the plants and keep the leaves dry.",
     "Check the rows every day and remove leaves with symptoms."),
)


def _day(date: datetime.date) -> str:
    """Written as in the app: Thu, 31 Dec."""
    return f"{date:%a}, {date.day} {date:%b}"


def _clock(time: datetime.datetime) -> str:
    """Written as in the app: 5:30 am."""
    return f"{time:%I:%M %p}".lstrip("0").lower()


def _window_text(window: dict) -> str:
    if not window["available"]:
        return "No safe spraying time is forecast for the next 48 hours, so wait for better weather."
    start, end = (datetime.datetime.fromisoformat(window[key]) for key in ("start", "end"))
    return f"Next safe spraying time: {_day(start)}, {_clock(start)} to {_clock(end)}."


def action_plans(scans: list[dict], temp: float, humidity: float, days: list[dict], window: dict) -> list[dict]:
    """What to do about each disease the farmer has found, given the forecast."""
    rain_day = next((day for day in days if day["rainfall"] > 1), None)
    plans = []
    for scan in scans:
        name = scan.get("disease") or scan.get("raw_class") or "Unknown disease"
        text = name.lower().replace("_", " ")
        _, spray, water, hygiene = next(
            care for care in _CARE if not care[0] or any(word in text for word in care[0])
        )
        if rain_day:
            date = _day(datetime.date.fromisoformat(rain_day["date"]))
            reason = (f"{rain_day['rainfall']} mm of rain is forecast for {date}. "
                      "Rain and wet leaves can spread the disease.")
        elif humidity > 75:
            reason = f"Humidity of {humidity:.0f}% keeps leaves wet, which can help the disease spread."
        else:
            reason = f"{temp:.0f} °C and {humidity:.0f}% humidity do not speed up the disease much."
        plans.append({
            "scan_id": scan.get("scan_id"),
            "crop": (scan.get("crop") or "").lower(),
            "disease": name,
            "certainty": scan.get("certainty"),
            "created_at": scan.get("created_at"),
            "threat_level": "HIGH" if rain_day or humidity > 75 else "MODERATE",
            "weather_catalyst": reason,
            "spray_action": f"{spray}. {_window_text(window)}" if spray else "Do not spray against the virus. No chemical cures it.",
            "irrigation_action": water,
            "cultural_action": hygiene,
        })
    return plans
