"""
Turns the model's probabilities into an outcome. The app and the test script in
ml_models/disease use this same code, so the measured results fit the app.
"""

OTHER = "background_other"
WRONG_CROP_SHARE = 0.2  # our choice: below this, another crop is clearly more likely


def crop_of(name: str) -> str:
    return "" if name == OTHER else name.split("_")[0]


def decide(chances: dict[str, float], crop: str, min_confidence: float, likely_confidence: float | None) -> dict:
    """
    outcome: disease, healthy, unclear, other_plant or wrong_crop.
    ranked: the classes of the chosen crop, the most likely first.
    """
    totals: dict[str, float] = {}
    for name, chance in chances.items():
        totals[crop_of(name)] = totals.get(crop_of(name), 0) + chance
    winner, share = max(totals, key=totals.get), totals[crop]
    if winner == "":
        return {"outcome": "other_plant"}
    if winner != crop and share < WRONG_CROP_SHARE:
        return {"outcome": "wrong_crop", "looks_like": winner}

    # The farmer knows the crop, so only its classes are compared with each other
    ranked = sorted(((name, chance / share) for name, chance in chances.items() if crop_of(name) == crop), key=lambda item: -item[1])
    name, chance = ranked[0]
    if chance < min_confidence:
        return {"outcome": "unclear"}
    likely = likely_confidence is not None and chance >= likely_confidence
    return {"outcome": "healthy" if name.endswith("_healthy") else "disease",
            "certainty": "likely" if likely else "possible", "ranked": ranked}
