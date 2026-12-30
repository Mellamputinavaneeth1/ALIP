"""
All limits used by the weather advice, in one place.

"Document" marks values from the project document. The rest are project choices,
because the document gives no number. None of them has been checked for a
specific crop or region, so they are general guidance.
"""

GUIDANCE_NOTE = (
    "These are general limits. The right choice also depends on your crop, soil and "
    "product label, so check with your local agriculture office."
)

# ── Farm score (document: weights and full-score ranges) ──────────────────────
SCORE_WEIGHTS = {
    "temperature": 0.20, "humidity": 0.20, "wind": 0.15,
    "rainfall": 0.20, "environmental_risk": 0.15, "field_conditions": 0.10,
}
# (zero below, full from, full to, zero above). Between them the score is linear.
TEMPERATURE_RANGE = (5, 20, 32, 42)   # zero where the document calls field work unsafe
HUMIDITY_RANGE = (0, 40, 70, 100)
WIND_RANGE = (-1, 0, 5, 25)           # document
RAIN_RANGE = (-1, 0, 0, 10)           # zero at heavy rain
GOOD_SCORE, FAIR_SCORE = 70, 40

# ── Farm activities (document, except the two rain amounts for field work) ────
# Spraying is also unsafe if rain is expected in the next 3 hours: project choice.
SPRAY_WIND_UNSAFE, SPRAY_WIND_WARNING = 15, 10              # km/h
SPRAY_HUMIDITY_UNSAFE, SPRAY_HUMIDITY_WARNING = 90, 80      # %
IRRIGATION_RAIN_UNSAFE = 5                                  # mm today
FERTILIZER_HUMIDITY_WARNING = 85
HARVEST_HUMIDITY_UNSAFE = 85
FIELD_WORK_TOO_HOT, FIELD_WORK_TOO_COLD = 42, 5             # °C
HEAVY_RAIN, MODERATE_RAIN = 10, 2                           # mm today, project choice

# ── Environmental risk: (limit, points lost). Project choice ──────────────────
HEAT_RISK = ((35, 30), (32, 15))        # above
COLD_RISK = ((5, 40), (10, 20))         # below
HUMIDITY_RISK = ((85, 30),)             # above
RAIN_RISK = ((10, 30), (5, 15))         # above
WIND_RISK = ((15, 15),)                 # above

# ── Field conditions. Project choice ──────────────────────────────────────────
# Rain minus evaporation over 24 hours, and evaporation alone, in mm.
SURPLUS_RANGE = (-101, -100, 5, 25)     # only too much water lowers this score
EVAPORATION_RANGE = (-1, 0, 5, 10)

# ── Alerts. Project choice ────────────────────────────────────────────────────
HEAT_ALERT = 40
HUMIDITY_ALERT = 90
# A notification is sent only from "heavy rain" as the India Meteorological
# Department defines it, so farmers do not get one on every monsoon day.
HEAVY_RAIN_WARNING = 64.5                                   # mm in 24 hours

# ── Trucks (Module 7). Project choice ────────────────────────────────────────
# The risk becomes medium, high and critical at these values, in 24 hours.
TRANSPORT_RAIN_MM = (5, 15, 30)
TRANSPORT_WIND_KMH = (20, 40, 60)
TRANSPORT_HEAT_C = (30, 35, 40, 45)     # no risk up to the first value
