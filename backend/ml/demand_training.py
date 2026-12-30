"""
Training and evaluation of the demand model (Gradient Boosting).

The model learns from data/demand_estimates.csv, which is itself calculated from
population and use per person. A good score therefore shows that the model copies
that calculation for a region it has not seen. It does NOT show that the figures
match real demand, because nobody has measured that.

All rows of one region stay together in either training or testing. Otherwise
the model would be tested on a region it already knows.
"""

import csv
from pathlib import Path

import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "demand_estimates.csv"

CROPS = ("rice", "wheat", "maize", "cotton", "groundnut", "soybean", "tomato", "onion", "potato", "banana")
REGION_TYPES = ("rural", "semi-urban", "urban")
MARKET_SIZES = ("small", "medium", "large")

# The document also lists season and month. No source says how demand changes
# during the year, so they would only add noise and are left out.
DOCUMENTED = ("crop", "region_type", "population_density", "market_size")
FULL = (*DOCUMENTED, "population", "kg_per_person_month")

SETTINGS = {"n_estimators": 100, "max_depth": 4, "learning_rate": 0.1, "random_state": 42}  # from the document
FOLDS = 5


def load_rows() -> list[dict]:
    with DATA_PATH.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        for key in ("population_density", "population", "kg_per_person_month", "daily_need_kg"):
            row[key] = float(row[key])
    return rows


def features(row: dict, names=FULL) -> list[float]:
    values = {
        **row,
        "crop": CROPS.index(row["crop"]),
        "region_type": REGION_TYPES.index(row["region_type"]),
        "market_size": MARKET_SIZES.index(row["market_size"]),
    }
    return [values[name] for name in names]


def train(rows: list[dict], names=FULL) -> GradientBoostingRegressor:
    """Learns the logarithm, because need ranges from tens to hundreds of thousands of kg."""
    model = GradientBoostingRegressor(**SETTINGS)
    return model.fit([features(row, names) for row in rows], np.log([row["daily_need_kg"] for row in rows]))


def predict(model, rows: list[dict], names=FULL) -> np.ndarray:
    return np.exp(model.predict([features(row, names) for row in rows]))


# ── Simple methods to compare with ────────────────────────────────────────────

def _crop_average(training: list[dict], testing: list[dict]) -> np.ndarray:
    """The same middle value for every region."""
    middle = {crop: np.median([row["daily_need_kg"] for row in training if row["crop"] == crop]) for crop in CROPS}
    return np.array([middle[row["crop"]] for row in testing])


def _linear(training: list[dict], testing: list[dict]) -> np.ndarray:
    def inputs(rows):
        return [[np.log(row["population"]), np.log(row["kg_per_person_month"])] for row in rows]
    model = LinearRegression().fit(inputs(training), np.log([row["daily_need_kg"] for row in training]))
    return np.exp(model.predict(inputs(testing)))


METHODS = {
    "gradient_boosting": lambda training, testing: predict(train(training), testing),
    "gradient_boosting_documented_inputs":
        lambda training, testing: predict(train(training, DOCUMENTED), testing, DOCUMENTED),
    "same_value_for_every_region": _crop_average,
    "linear_regression_on_logs": _linear,
}


def _scores(actual: np.ndarray, predicted: np.ndarray) -> dict:
    return {
        "r2": round(r2_score(actual, predicted), 4),
        "r2_of_logs": round(r2_score(np.log(actual), np.log(predicted)), 4),
        "mae_kg_per_day": round(mean_absolute_error(actual, predicted), 1),
        "rmse_kg_per_day": round(mean_squared_error(actual, predicted) ** 0.5, 1),
        "median_error_percent": round(float(np.median(np.abs(predicted / actual - 1)) * 100), 1),
    }


def evaluate() -> dict:
    rows = load_rows()
    actual = np.array([row["daily_need_kg"] for row in rows])
    folds = list(GroupKFold(FOLDS).split(rows, groups=[row["region"] for row in rows]))
    results = {}
    for name, method in METHODS.items():
        predicted = np.zeros(len(rows))
        for training, testing in folds:
            predicted[testing] = method([rows[i] for i in training], [rows[i] for i in testing])
        results[name] = _scores(actual, predicted)
    model = train(rows)
    return {
        "what_this_measures": "How well each method copies the population estimate for regions left out of "
                              "training. It is not accuracy against real demand.",
        "rows": len(rows), "regions": len({row["region"] for row in rows}), "crops": len(CROPS),
        "method": f"{FOLDS}-fold cross-validation, all rows of a region kept together",
        "settings": SETTINGS,
        "results": results,
        "known_regions": _scores(actual, predict(model, rows)),
        "feature_importance": {name: round(float(value), 4) for name, value in zip(FULL, model.feature_importances_)},
    }
