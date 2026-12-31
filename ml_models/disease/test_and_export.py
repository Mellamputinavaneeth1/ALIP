"""
Step 3 of 3: tests the trained model and writes the files that the app uses.

    python ml_models/disease/test_and_export.py --name final

The certainty limits are chosen on the validation photos. The test photos are
used once, after every choice is made. Results by group are saved next to the
model in backend/data/disease_model_info.json.
"""

import argparse
import datetime
import hashlib
import json
import sys

import numpy as np
import torch
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support

from train import DEVICE, HERE, WORK, answers, build

BACKEND = HERE.parents[1] / "backend"
DATA = BACKEND / "data"
sys.path.insert(0, str(BACKEND))
from services.disease_decision import OTHER, crop_of, decide  # noqa: E402  the same code as in the app

ANSWER_FROM, LIKELY_FROM = 0.70, 0.80  # wanted share of right answers for "possible" and "likely"
# Needed on the field test. If one is missed, the app gives no "likely" results and names no products.
NEEDED = {"right when answered": 0.70, "photos answered": 0.40, "other plants refused": 0.80}


def fit_temperature(logits: torch.Tensor, right: torch.Tensor) -> float:
    """Makes the probabilities match how often the model is right."""
    options = np.arange(0.4, 3.01, 0.05)
    losses = [torch.nn.functional.cross_entropy(logits / float(value), right).item() for value in options]
    return round(float(options[int(np.argmin(losses))]), 2)


def app_answers(chances: np.ndarray, right: np.ndarray, names: list[str], low: float, high: float | None) -> list[dict]:
    """What the app says when the farmer chooses the right crop."""
    found = []
    for row, code in zip(chances, right):
        if names[code] != OTHER:
            result = decide(dict(zip(names, row.tolist())), crop_of(names[code]), low, high)
            answered = "ranked" in result
            found.append({"outcome": result["outcome"], "certainty": result.get("certainty"), "answered": answered,
                          "chance": result["ranked"][0][1] if answered else None,
                          "right": answered and result["ranked"][0][0] == names[code]})
    return found


def summary(found: list[dict]) -> dict:
    share = lambda some: {"photos": len(some), "right": sum(item["right"] for item in some),
                          "accuracy": round(sum(item["right"] for item in some) / len(some), 4) if some else None}
    answered = [item for item in found if item["answered"]]
    return {"photos": len(found), "share_answered": round(len(answered) / len(found), 4), "answered": share(answered),
            **{level: share([item for item in answered if item["certainty"] == level]) for level in ("likely", "possible")},
            "outcomes": {name: sum(item["outcome"] == name for item in found)
                         for name in ("disease", "healthy", "unclear", "other_plant", "wrong_crop")}}


def choose_limits(chances: np.ndarray, right: np.ndarray, names: list[str]) -> tuple[float, float | None, list[dict]]:
    """The lowest limits that reach the wanted shares of right answers, with at least 30 photos."""
    answered = [item for item in app_answers(chances, right, names, 0, None) if item["answered"]]
    table = []
    for limit in np.arange(0.30, 0.96, 0.05):
        some = [item["right"] for item in answered if item["chance"] >= limit]
        table.append({"limit": round(float(limit), 2), "answered": len(some), "accuracy": round(float(np.mean(some)), 4) if some else None})
    good = lambda wanted: next((row["limit"] for row in table if row["answered"] >= 30 and row["accuracy"] >= wanted), None)
    low = good(ANSWER_FROM)
    if low is None:
        low = max((row for row in table if row["answered"] >= 30), key=lambda row: row["accuracy"])["limit"]
    return low, good(LIKELY_FROM), table


def measure(chances: np.ndarray, right: np.ndarray, names: list[str], low: float, high: float | None) -> dict:
    """"model" is the plain model with all classes, "app" is what the farmer gets."""
    known = right != names.index(OTHER)
    guess = chances.argmax(1)
    labels = np.unique(right[known])
    precision, recall, f1, count = precision_recall_fscore_support(right[known], guess[known], labels=labels, zero_division=0)
    result = {
        "model": {"photos": int(known.sum()), "accuracy": round(float((guess == right)[known].mean()), 4), "f1_macro": round(float(f1.mean()), 4)},
        "app": summary(app_answers(chances, right, names, low, high)),
        "per_class": {names[label]: {"photos": int(n), "precision": round(float(p), 3), "recall": round(float(r), 3), "f1": round(float(f), 3)}
                      for label, p, r, f, n in zip(labels, precision, recall, f1, count)},
        "confusion_matrix": confusion_matrix(right[known], guess[known], labels=range(len(names))).tolist(),
    }
    if (~known).any():  # other plants, for each crop that a farmer could choose by mistake
        refused = ["ranked" not in decide(dict(zip(names, row.tolist())), crop, low, high)
                   for row in chances[~known] for crop in ("tomato", "potato", "corn", "pepper")]
        result["other_plants"] = {"photos": int((~known).sum()), "refused": round(float(np.mean(refused)), 4)}
    return result


def main() -> None:
    options = argparse.ArgumentParser()
    options.add_argument("--name", default="final")
    options.add_argument("--validation-only", action="store_true", help="compare models without looking at the test photos")
    chosen = options.parse_args()

    photos = json.loads((WORK / "photos.json").read_text(encoding="utf-8"))
    pixels = np.load(WORK / "pixels.npy", mmap_mode="r")
    training = json.loads((WORK / f"{chosen.name}.json").read_text(encoding="utf-8"))
    names = training["classes"]
    model = build(len(names)).to(DEVICE)
    model.load_state_dict(torch.load(WORK / f"{chosen.name}.pt", map_location=DEVICE, weights_only=True))
    # Saved with half the digits: half the size. Tested in this form.
    weights = {name: value.half() if value.is_floating_point() else value for name, value in model.state_dict().items()}
    model.load_state_dict({name: value.float() if value.is_floating_point() else value for name, value in weights.items()})

    def run(part: str) -> tuple[torch.Tensor, np.ndarray]:
        some = [photo for photo in photos if photo["part"] == part]
        return answers(model, pixels, np.array([photo["row"] for photo in some])), np.array([names.index(photo["label"]) for photo in some])

    lab, field = run("val"), run("field_val")
    # Field photos are what farmers send, so they set the temperature and the limits
    temperature = fit_temperature(field[0], torch.from_numpy(field[1]))
    chance = lambda logits: torch.softmax(logits / temperature, 1).numpy()
    low, high, table = choose_limits(chance(field[0]), field[1], names)
    show = lambda title, result: print(f"{title:22}", {key: value for key, value in result.items() if key not in ("per_class", "confusion_matrix")})
    print("temperature", temperature, "limits", low, high)
    for row in table:
        print("  ", row)
    validation = {"laboratory": measure(chance(lab[0]), lab[1], names, low, high), "field": measure(chance(field[0]), field[1], names, low, high)}
    for title, result in validation.items():
        show("validation " + title, result)
    if chosen.validation_only:
        return

    runs = {title: run(part) for title, part in (("laboratory", "test"), ("field", "field_test"), ("project_photos", "own"))}
    test_all = lambda likely: {title: measure(chance(logits), right, names, low, likely) for title, (logits, right) in runs.items()}
    tests = test_all(high)
    reached = dict(zip(NEEDED, (tests["field"]["app"]["answered"]["accuracy"], tests["field"]["app"]["share_answered"],
                                tests["field"]["other_plants"]["refused"])))
    missed = [name for name, value in NEEDED.items() if reached[name] < value]
    not_used = None
    if missed:
        not_used = {"limit": high, **tests["field"]["app"]["likely"]}
        high, tests = None, test_all(None)
        print("MISSED:", missed, "so the app gives no likely results")
    for title, result in tests.items():
        show("TEST " + title, result)
    for name, row in tests["field"]["per_class"].items():
        print(f"   {name:32} {row}")

    torch.save(weights, DATA / "disease_model.pt")
    parts = {}
    for photo in photos:
        key = f"{photo['source']}_{photo['part']}"
        parts[key] = parts.get(key, 0) + 1
    info = {
        "version": f"efficientnet_b0_{datetime.date.today():%Y%m%d}",
        "sha256": hashlib.sha256((DATA / "disease_model.pt").read_bytes()).hexdigest(),
        "classes": names, "temperature": temperature, "min_confidence": low, "likely_confidence": high,
        "field_check": {"needed": NEEDED, "reached": reached, "missed": missed, "likely_not_used": not_used},
        # Small groups say too little to be shown
        "shown_to_user": {level: {key: tests["field"]["app"][level][key] for key in ("photos", "right")}
                          for level in ("likely", "possible") if tests["field"]["app"][level]["photos"] >= 20},
        "no_field_test": [name for name in names if name != OTHER and name not in tests["field"]["per_class"]],
        "note": "Laboratory: PlantVillage photos of leaves that were not used in training. Field: the test photos of PlantDoc. "
                "model is the plain model, app is what a farmer gets after choosing the right crop.",
        "photos": parts, "training": training, "limits_tried": table, "validation": validation, "test": tests,
    }
    (DATA / "disease_model_info.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print("Saved", DATA / "disease_model.pt", (DATA / "disease_model.pt").stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
