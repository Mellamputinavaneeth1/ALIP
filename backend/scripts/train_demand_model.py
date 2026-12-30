"""
Trains the demand model on data/demand_estimates.csv and saves its test results.

    python scripts/train_demand_model.py
"""

import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

import joblib  # noqa: E402

from ml import demand_training  # noqa: E402

if __name__ == "__main__":
    report = demand_training.evaluate()
    joblib.dump(demand_training.train(demand_training.load_rows()), BACKEND / "data" / "demand_model.pkl")
    text = json.dumps(report, indent=2)
    (BACKEND / "data" / "demand_model_info.json").write_text(text + "\n", encoding="utf-8")
    print(text)
