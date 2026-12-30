"""Scores the 15 field crops of the regional model for one district and season."""

import functools
import os

import joblib
import numpy as np
import pandas as pd

from ml.data.build_training_table import FEATURE_COLS
from ml.data.district_centroids import ALL_CROPS

MODELS_DIR = os.path.join(os.path.dirname(__file__), "..", "models")


@functools.lru_cache(maxsize=1)
def load_model() -> tuple:
    """The regional model and its probability calibrator."""
    return (
        joblib.load(os.path.join(MODELS_DIR, "crop_model_regional.pkl")),
        joblib.load(os.path.join(MODELS_DIR, "calibrator.pkl")),
    )


def build_vector(features: dict, crop: str) -> list:
    """Feature values in the order used for training. Missing values stay missing."""
    vector = []
    for column in FEATURE_COLS:
        if column.startswith("crop_"):
            vector.append(1.0 if column == f"crop_{crop}" else 0.0)
        else:
            value = features.get(column)
            vector.append(np.nan if value is None else float(value))
    return vector


def score_candidate_crops(features: dict) -> list:
    """All crops with their calibrated probability, best first."""
    model, calibrator = load_model()
    table = pd.DataFrame([build_vector(features, crop) for crop in ALL_CROPS], columns=FEATURE_COLS, dtype=float)
    raw = model.predict_proba(table)[:, 1]
    calibrated = np.clip(calibrator.predict(raw), 0.0, 1.0)
    results = [
        {"crop": crop, "score": round(float(score), 4), "raw_probability": round(float(probability), 4)}
        for crop, score, probability in zip(ALL_CROPS, calibrated, raw)
    ]
    return sorted(results, key=lambda item: item["score"], reverse=True)
