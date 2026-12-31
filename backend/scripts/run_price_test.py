"""
Runs the onion price test of docs/PRICE_TEST_PLAN.md and saves the results in evaluation/.

    python scripts/run_price_test.py            2014-2019; later years are not loaded
    python scripts/run_price_test.py --final    2020-2024; works only once
    python scripts/run_price_test.py --corrected    2020-2024 again, after the fault described in the plan; only once

The price file (108 MB, CC BY 4.0) has to be saved by hand from
https://data.mendeley.com/datasets/ds9jmxp9zy/1 as ml_models/work/onion_prices_mendeley.parquet
"""

import argparse
import hashlib
import json
import sys
from dataclasses import asdict
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

import pandas as pd  # noqa: E402

from ml import price_test as test  # noqa: E402
from services.net_return_service import Costs  # noqa: E402

SOURCE = BACKEND.parent / "ml_models" / "work" / "onion_prices_mendeley.parquet"
CHECKSUM = "392da11330e7d3166df07e7b4e154c64934bfd450221afa8b4024e2cf1124006"
FIRST_RESULT, FINAL_RESULT = (BACKEND / "evaluation" / f"price_test_{name}.json" for name in ("2019", "final"))
CORRECTED_RESULT = BACKEND / "evaluation" / "price_test_final_corrected.json"
COLUMNS = {"date": "date", "district": "district", "market": "market", "variety": "variety", "grade": "grade",
           "arrivals_tonnes": "tonnes", "min_price_rs_qtl": "low", "max_price_rs_qtl": "high",
           "modal_price_rs_qtl": "price"}
LARGE_MARKET_TONNES = 100     # the load of 10 tonnes is then at most a tenth of a usual day
PAIRS = (("F", "E"), ("F2", "E"), ("F", "A"), ("E", "A"), ("E", "B"), ("E", "C"), ("E", "D"), ("H", "E"))


def load(last_day: str) -> pd.DataFrame:
    if not SOURCE.exists():
        raise SystemExit(f"The price file is missing: {SOURCE}. The text at the top of this script says where to get it.")
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != CHECKSUM:
        raise SystemExit("The price file is not the published version.")
    rows = pd.read_parquet(SOURCE, columns=list(COLUMNS)).rename(columns=COLUMNS)
    return rows[rows.date <= last_day]


def period(prices: pd.DataFrame, first: str, last: str) -> dict:
    """The main result and the checks that need no other costs or prices."""
    cases = test.replay(prices, first, last)
    split = cases.dropna(subset=["E", "F"])
    return {
        "days": [first, last], **test.summary(cases),
        "differences": {f"{a} - {b}": test.difference(cases, a, b) for a, b in PAIRS},
        "F - E, blocks of 7 days": test.difference(cases, "F", "E", block_days=7),
        "F - E, blocks of 28 days": test.difference(cases, "F", "E", block_days=28),
        "F - E, failed trips counted": test.difference(cases, "F", "E", failed=True),
        "same_choice_F_and_E": round(float((split.F_to == split.E_to).mean()), 3),
        "F - E by home region": {home: {"mean": round(float((part.F - part.E).mean()), 1), "cases": len(part)}
                                 for home, part in split.groupby("home")},
        "F - E by year": {str(year): round(float((part.F - part.E).mean()), 1)
                          for year, part in split.groupby(split.date.dt.year)},
    }


def checks(rows: pd.DataFrame, prices: pd.DataFrame, markets: dict, first: str, last: str) -> dict:
    """The other values from the plan, one at a time."""
    rules = ("A", "E", "F", "H")
    result = {}

    def add(name, table, costs=Costs(), load_kg=10_000, without=()):
        cases = test.replay(table, first, last, load_kg, costs, rules)
        cases = cases[~cases.home.isin(without)]
        result[name] = {f"{a} - {b}": test.difference(cases, a, b) for a, b in (("F", "E"), ("F", "A"), ("E", "A"), ("H", "E"))}

    for name, (costs, load_kg) in test.variants().items():
        add(name, prices, costs, load_kg)
    add("same quality everywhere", test.same_quality(prices))
    fresh = test.price_table(rows[~rows.stale], markets, str(prices.index[0].date()), str(prices.index[-1].date()))
    add("without old prices", fresh)
    large = [region for region, info in markets.items() if info["tonnes"] >= LARGE_MARKET_TONNES]
    add("only large markets", prices[large])
    add("large, same quality", test.same_quality(prices)[large])
    add("without Bangalore, Mysore", prices, without=("Bangalore", "Mysore"))
    return result


def show(name: str, result: dict) -> None:
    print(f"\n{name}: {result['cases']} of {result['of']} cases, Rs per 100 kg")
    print(pd.DataFrame(result["rules"]).T.to_string())
    for pair, value in result["differences"].items():
        print(f"  {pair:8} {value['mean']:8.1f}  ({value['low']} to {value['high']})  {value['result']}")
    for key in ("F - E, blocks of 7 days", "F - E, blocks of 28 days", "F - E, failed trips counted",
                "same_choice_F_and_E", "F - E by home region", "F - E by year"):
        print(" ", key, result[key])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--final", action="store_true", help="opens 2020-2024. Works only once")
    parser.add_argument("--corrected", action="store_true", help="repeats 2020-2024 after the corrected fault. Works only once")
    chosen = parser.parse_args()
    final, target = chosen.final or chosen.corrected, CORRECTED_RESULT if chosen.corrected else FINAL_RESULT
    if final and target.exists():
        raise SystemExit(f"The final years were already opened: {target}")
    if chosen.corrected and not FINAL_RESULT.exists():
        raise SystemExit("There is no first final result to correct.")
    if final and not FIRST_RESULT.exists():
        raise SystemExit("Run the test for the years up to 2019 first.")

    last_day = "2024-12-31" if final else test.CHOOSE[1]
    rows, log = test.clean(load(last_day))
    markets = test.choose_markets(rows)
    prices = test.price_table(rows, markets, test.TRAIN[0], last_day)
    periods = {"2020-2022": ("2020-01-01", "2022-12-31"), "2023-2024": ("2023-01-01", "2024-12-31")} if final else {
        "2014-2018": test.TRAIN, "2019": test.CHOOSE}
    main_period = list(periods)[-1]
    output = {
        "plan": "docs/PRICE_TEST_PLAN.md", "unit": "Rs per 100 kg", "cleaning": log, "costs": asdict(Costs()),
        "markets": markets, "markets_in_reach": test.regions_used(markets),
        "periods": {name: period(prices, *days) for name, days in periods.items()},
        f"checks for {main_period}": checks(rows, prices, markets, *periods[main_period]),
    }
    (target if final else FIRST_RESULT).write_text(json.dumps(output, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print("Cleaning:", log)
    print(pd.DataFrame(markets).T.assign(in_reach=pd.Series(output["markets_in_reach"])).to_string())
    for name, result in output["periods"].items():
        show(name, result)
    print(f"\nChecks for {main_period}")
    for name, pairs in output[f"checks for {main_period}"].items():
        print(f"  {name:26}", " | ".join(f"{pair}: {v['mean']:7.1f} ({v['low']} to {v['high']})" for pair, v in pairs.items()))


if __name__ == "__main__":
    main()
