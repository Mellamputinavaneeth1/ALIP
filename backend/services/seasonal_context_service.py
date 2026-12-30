"""
Whether high supply is normal for this crop at this time of the year.

These are general patterns for India. The percentages came with the first version
of the project and have no recorded source, so check them before quoting them.
"""

from config.clock import india_today
from data.crops import SEASON_MONTHS

MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July",
               "August", "September", "October", "November", "December")
NOTE = "General pattern for India, not a measurement in this region."

# crop: [(season, peak months, what happens, eases by itself?, how it eases, price history)]
PATTERNS = {
    "rice": [
        ("kharif", (9, 10, 11), "Oct-Nov peak arrivals from the kharif harvest", True,
         "Eases by December as the harvest ends", "October prices typically drop 15-25% from September"),
        ("rabi", (3, 4), "March-April rabi harvest arrivals", True,
         "Eases by May as planting begins", "March prices drop 10-15% from February"),
        ("zaid", (5, 6), "Late clearing of kharif stocks", True,
         "Supply falls as kharif planting begins in June-July", "Prices settle in May-June"),
    ],
    "wheat": [("rabi", (3, 4, 5), "March-May rabi harvest peak", True,
               "Eases by June as storage takes up the excess", "April prices drop 10-20% from the March peak")],
    "maize": [("kharif", (9, 10), "September-October harvest", True,
               "Settles by November", "Prices drop 15-30% during the peak harvest")],
    "cotton": [("kharif", (10, 11, 12), "Oct-Dec picking season peak", True,
                "Eases by January as picking ends", "November prices are typically 10-15% below the support price")],
    "sugarcane": [("kharif", (11, 12, 1, 2), "Nov-Feb crushing season", False,
                   "Mills have to take up the supply", "Oversupply lasts for the whole crushing season")],
    "groundnut": [("kharif", (10, 11), "Oct-Nov harvest arrivals", True,
                   "Settles by December", "Prices drop 20-30% during peak arrivals")],
    "soybean": [("kharif", (10, 11), "Oct-Nov harvest peak", True,
                 "Eases by December as processors take up supply", "Prices drop 15-25% from September")],
    "tomato": [("rabi", (1, 2, 3), "Jan-Mar winter harvest", True,
                "Corrects quickly because the crop spoils quickly", "Prices can fall 50-70% during the peak")],
    "onion": [("rabi", (4, 5), "April-May rabi harvest", True,
               "Eases as storage takes up the excess", "April prices can drop 40-60% before storage begins")],
    # Harvest months: RBI working paper 8/2024, see data/market_info.py
    "potato": [("rabi", (1, 2, 3), "Main harvest in the northern and eastern states", True,
                "Eases as cold stores take up the crop", "Prices are usually lowest around the harvest")],
}


def get_seasonal_context(crop: str, supply_trend: str = "stable", oversupplied: bool = True,
                         month: int | None = None, harvest_here: bool | None = None) -> dict:
    month = month or india_today().month
    name = MONTH_NAMES[month - 1]
    result = {"month": month, "month_name": name, "season": SEASON_MONTHS[month], "note": NOTE}
    patterns = PATTERNS.get(crop)
    if not patterns:
        return {**result, "has_pattern": False, "is_peak_month": False, "self_correction_likely": False,
                "peak_months": [], "reasoning": f"There is no seasonal pattern for {crop} in ALIP.",
                "recommendation": "Decide by the supply and the urgency score."}

    peaks = sorted({peak for pattern in patterns for peak in pattern[1]})
    current = next((pattern for pattern in patterns if month in pattern[1]), None)
    result.update(has_pattern=True, is_peak_month=bool(current), peak_months=peaks, self_correction_likely=False)
    if not current:
        months = ", ".join(MONTH_NAMES[peak - 1] for peak in peaks)
        if harvest_here:  # the state's own months say more than the pattern for all of India
            return {**result,
                    "reasoning": f"It is harvest time for {crop} in this state, so more supply is normal. "
                                 f"For India as a whole, supply peaks in {months}.",
                    "recommendation": "The harvest can go on, so do not wait for the supply to ease by itself."
                                      if oversupplied else "Nothing unusual."}
        return {**result,
                "reasoning": f"{name} is not a usual peak month for {crop}. Peak supply is in {months}.",
                "recommendation": "High supply is unusual now, so do not wait for it to ease by itself."
                                  if oversupplied else "Nothing unusual."}

    season, _, what, eases, how, prices = current
    growing = supply_trend in ("rapidly_increasing", "increasing")
    result.update(season=season, self_correction_likely=eases and not growing)
    reasoning = f"{name} is a usual peak month for {crop}: {what}. {how}. {prices}."
    if not eases:
        advice = "This kind of oversupply does not ease by itself. Look for another market."
    elif growing:
        advice = "Supply is still growing, so the peak has not passed. Do not wait for it to ease."
    else:
        advice = "Supply may ease by itself. If the crop can be stored, watch it for a few days first."
    return {**result, "reasoning": reasoning, "recommendation": advice if oversupplied else "Nothing unusual."}
