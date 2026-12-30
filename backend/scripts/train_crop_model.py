"""
Trains the Random Forest crop model with the documented settings and saves it
together with its test results.

    cd backend
    venv\\Scripts\\python.exe scripts\\train_crop_model.py

Writes to backend/data: crop_model.pkl, label_encoder.pkl, crop_model_info.json
"""

import hashlib
import json
from pathlib import Path

import joblib
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
SETTINGS = {"n_estimators": 100, "max_depth": 10, "random_state": 42}
SPLIT = {"test_size": 0.2, "random_state": 42}


def train() -> tuple[RandomForestClassifier, LabelEncoder, dict]:
    csv = DATA_DIR / "Crop_recommendation.csv"
    data = pd.read_csv(csv)
    encoder = LabelEncoder().fit(data["label"])
    x_train, x_test, y_train, y_test = train_test_split(
        data[FEATURES], encoder.transform(data["label"]), **SPLIT
    )
    model = RandomForestClassifier(**SETTINGS).fit(x_train, y_train)
    predicted = model.predict(x_test)

    precision, recall, f1, _ = precision_recall_fscore_support(y_test, predicted, average="macro", zero_division=0)
    per_crop = precision_recall_fscore_support(
        y_test, predicted, labels=range(len(encoder.classes_)), zero_division=0
    )
    info = {
        "model": "RandomForestClassifier",
        "settings": SETTINGS,
        "split": SPLIT,
        "scikit_learn": sklearn.__version__,
        # Line endings are normalised, because Git changes them on Windows.
        "dataset_sha256": hashlib.sha256(csv.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
        "rows": {"train": len(x_train), "test": len(x_test)},
        "note": "Tested on held-out rows of the same dataset. This is not accuracy on real farms.",
        "test_results": {
            "accuracy": round(float(accuracy_score(y_test, predicted)), 4),
            "precision_macro": round(float(precision), 4),
            "recall_macro": round(float(recall), 4),
            "f1_macro": round(float(f1), 4),
        },
        "per_crop": {
            crop: {"precision": round(float(p), 4), "recall": round(float(r), 4),
                   "f1": round(float(f), 4), "test_rows": int(n)}
            for crop, p, r, f, n in zip(encoder.classes_, *per_crop)
        },
        "confusion_matrix": {
            "labels": list(encoder.classes_),
            "rows_actual_columns_predicted": confusion_matrix(
                y_test, predicted, labels=range(len(encoder.classes_))
            ).tolist(),
        },
        "input_ranges": {
            feature: [round(float(data[feature].min()), 1), round(float(data[feature].max()), 1)]
            for feature in FEATURES
        },
    }
    return model, encoder, info


if __name__ == "__main__":
    trained_model, label_encoder, model_info = train()
    joblib.dump(trained_model, DATA_DIR / "crop_model.pkl")
    joblib.dump(label_encoder, DATA_DIR / "label_encoder.pkl")
    (DATA_DIR / "crop_model_info.json").write_text(json.dumps(model_info, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(model_info["test_results"], indent=2))
