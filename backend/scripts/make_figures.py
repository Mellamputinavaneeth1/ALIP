"""
Draws the figures for the report, only from saved results.

    python scripts/run_evaluation.py         crop models and market ranking
    python scripts/measure_performance.py    response times
    python scripts/make_figures.py           this script

No number is typed in here. To change a figure, repeat the measurement.
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

BACKEND = Path(__file__).resolve().parents[1]
FIGURES = BACKEND / "journal_figures"
BLUE, GREY, INK, MUTED = "#2a78d6", "#b9c0c9", "#1f2933", "#5b6673"

plt.rcParams.update({
    "font.size": 11, "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
    "axes.edgecolor": GREY, "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 200,
})


def load(path: str) -> dict:
    return json.loads((BACKEND / path).read_text(encoding="utf-8"))


def save(figure, name: str, title: str, note: str) -> None:
    figure.suptitle(title, x=0.02, ha="left", fontsize=13, fontweight="bold")
    figure.text(0.02, 0.015, note, fontsize=8.5, color=MUTED)
    figure.tight_layout(rect=(0, 0.05, 1, 0.97))
    for kind in ("png", "pdf"):
        figure.savefig(FIGURES / f"{name}.{kind}", metadata={"CreationDate": None} if kind == "pdf" else None)
    plt.close(figure)
    print("Saved", name)


def bars(axis, names, values, labels, highlight=()) -> None:
    colors = [BLUE if not highlight or name in highlight else GREY for name in names]
    drawn = axis.barh(names, values, color=colors, height=0.6)
    axis.bar_label(drawn, labels, padding=4, fontsize=10)
    axis.invert_yaxis()
    axis.tick_params(length=0)
    axis.spines["bottom"].set_visible(False)
    axis.set_xticks([])
    axis.margins(x=0.14)


def crop_models(report: dict) -> None:
    models = report["crop_recommendation"]["baseline_comparison"]["models"]
    names = {"RandomForest": "Random forest (used)", "KNN": "K nearest neighbours",
             "SVM": "Support vector machine", "LogisticRegression": "Logistic regression"}
    figure, axis = plt.subplots(figsize=(8, 3.4))
    mistakes = [(1 - models[key]["accuracy_mean"]) * 100 for key in names]
    bars(axis, list(names.values()), mistakes, [f"{value:.1f}% wrong" for value in mistakes], ("Random forest (used)",))
    save(figure, "fig1_crop_models", "Crop recommendation: share of wrong answers",
         "5-fold cross-validation on 2,200 rows of a public dataset. This is not accuracy on real farms.")


def crop_confusion(info: dict) -> None:
    labels, matrix = info["confusion_matrix"]["labels"], info["confusion_matrix"]["rows_actual_columns_predicted"]
    figure, axis = plt.subplots(figsize=(9, 8.4))
    axis.imshow(matrix, cmap="Blues", vmin=0)
    top = max(map(max, matrix))
    for row, values in enumerate(matrix):
        for column, value in enumerate(values):
            if value:
                axis.text(column, row, value, ha="center", va="center", fontsize=9,
                          color="white" if value > top / 2 else INK)
    axis.set_xticks(range(len(labels)), labels, rotation=60, ha="right")
    axis.set_yticks(range(len(labels)), labels)
    axis.set(xlabel="Recommended crop", ylabel="Crop in the dataset")
    save(figure, "fig2_crop_confusion", "Crop recommendation: where the mistakes are",
         f"{info['rows']['test']} rows kept out of training. This is not accuracy on real farms.")


def crop_noise(report: dict) -> None:
    levels = report["crop_recommendation"]["noise_robustness"]
    figure, axis = plt.subplots(figsize=(8, 4.2))
    x = [float(level) * 100 for level in levels]
    y = [value["mean_accuracy"] * 100 for value in levels.values()]
    axis.plot(x, y, color=BLUE, linewidth=2, marker="o", markersize=7)
    for number in (0, len(x) - 1):
        axis.annotate(f"{y[number]:.0f}%", (x[number], y[number]), xytext=(0, 9), textcoords="offset points", ha="center")
    axis.set(xlabel="Random error added to each input (% of its standard deviation)", ylabel="Accuracy (%)", ylim=(0, 108))
    axis.grid(axis="y", color="#e8ebef")
    axis.set_axisbelow(True)
    save(figure, "fig3_crop_noise", "Crop recommendation: effect of wrong input values",
         "The error is simulated. The app's own soil values are estimates, so this matters in use.")


def demand_model(info: dict) -> None:
    names = {"gradient_boosting": "Gradient boosting (used)",
             "gradient_boosting_documented_inputs": "Without population and use per person",
             "same_value_for_every_region": "Same value for every region"}
    values = [info["results"][key]["median_error_percent"] for key in names]
    figure, axis = plt.subplots(figsize=(8, 3))
    bars(axis, list(names.values()), values, [f"{value:.1f}%" for value in values], ("Gradient boosting (used)",))
    save(figure, "fig4_demand_model", "Demand model: median difference from the population estimate",
         f"{info['rows']} rows, tested on regions left out of training. The target is an estimate, not measured demand.")


def ranking_factors(report: dict) -> None:
    study = report["ablation_study"]
    names = {"price_advantage": "Price", "demand_gap": "Demand gap", "transport": "Transport",
             "reliability": "Broker reliability", "storage": "Storage", "weather": "Weather", "saturation": "Market space"}
    rows = study["without_factor"]
    changed = [int(rows[key]["best_market_changed"].split()[0]) for key in names]
    figure, axis = plt.subplots(figsize=(8, 4))
    bars(axis, list(names.values()), changed, [str(value) for value in changed])
    save(figure, "fig5_ranking_factors", "Market ranking: how often the best market changes without a factor",
         f"{study['cases']} cases on an empty platform. The factors with 0 depend on brokers, listings and live weather, which were not present.")


def response_times(measured: dict) -> None:
    results = sorted(measured["results"].items(), key=lambda item: item[1]["median_ms"])
    figure, axis = plt.subplots(figsize=(8, 4.6))
    for row, (_, result) in enumerate(results):
        axis.scatter(result["all_ms"], [row] * len(result["all_ms"]), s=26, color=BLUE, alpha=0.25, linewidths=0)
        axis.plot([result["median_ms"]] * 2, [row - 0.3, row + 0.3], color=INK, linewidth=2)
        axis.text(result["median_ms"], row + 0.36, f"{result['median_ms']:.0f} ms", ha="center", va="bottom", fontsize=9)
    axis.set_yticks(range(len(results)), [name for name, _ in results])
    axis.set_xscale("log")
    axis.xaxis.set_major_formatter(lambda value, _: f"{value:g}")
    axis.set(xlabel="Milliseconds (logarithmic scale)", ylim=(-0.6, len(results) - 0.2))
    axis.tick_params(axis="y", length=0)
    axis.grid(axis="x", color="#e8ebef")
    axis.set_axisbelow(True)
    save(figure, "fig6_response_times", "Response time: every request, with the median",
         "Measured on one computer with sample data and local files, without internet services.")


def main() -> None:
    report, crop, demand = (load(path) for path in (
        "evaluation/evaluation_report.json", "data/crop_model_info.json", "data/demand_model_info.json"))
    crop_models(report)
    crop_confusion(crop)
    crop_noise(report)
    demand_model(demand)
    ranking_factors(report)
    response_times(load("evaluation/response_times.json"))


if __name__ == "__main__":
    main()
