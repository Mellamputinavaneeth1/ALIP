"""
Replays past days: what would each market rule have earned?

The rules and all values were fixed in docs/PRICE_TEST_PLAN.md before the first
run. Results are in Rs per 100 kg of the load that the broker had. "ALIP's present
ranking" (F) is the seven-factor ranking that the app had at that time.
"""

import dataclasses

import numpy as np
import pandas as pd

from data.regions import REGIONS
from ml import seven_factors
from services.net_return_service import Costs, net_at_home, net_if_sent, travel_days, truck_per_100kg
from services.region_service import get_distance_between
from services.shipment_service import MAX_DISTANCE_KM

TRAIN = ("2014-01-01", "2018-12-31")
CHOOSE = ("2019-01-01", "2019-12-31")
MIN_WEEKS, MIN_ARRIVALS_TONNES = 0.75, 10
PRICE_AGE_DAYS, SALE_WAIT_DAYS = 7, 2
OUTLIER_FACTOR, OUTLIER_DAYS, OUTLIER_REPORTS = 5, 28, 5
STALE_REPORTS = 5
HOME = -1
RULES = {
    "A": "Sell at home", "B": "Best market of 2014-2018", "C": "Highest last price",
    "D": "Last price minus the truck", "E": "Money left after all costs", "F": "ALIP's present ranking",
    "F2": "ALIP's full plan with a split load", "H": "Best choice if the future were known",
}

# ALIP region -> districts in the price file. Regions without a usable market are left out.
DISTRICTS = {
    "Hyderabad": ("Hyderabad",), "Medak": ("Medak",), "Kurnool": ("Kurnool",), "Pune": ("Pune",),
    "Nagpur": ("Nagpur",), "Nashik": ("Nashik",), "Aurangabad": ("Chattrapati Sambhajinagar",),
    "Mumbai": ("Mumbai",), "Bangalore": ("Bangalore",), "Mysore": ("Mysore",), "Delhi": ("Delhi",),
    "Lucknow": ("Lucknow",), "Varanasi": ("Varanasi",), "Jaipur": ("Jaipur",), "Jodhpur": ("Jodhpur",),
    "Indore": ("Indore",), "Bhopal": ("Bhopal",), "Kolkata": ("Kolkata",), "Ahmedabad": ("Ahmedabad",),
    "Surat": ("Surat",), "Amritsar": ("Amritsar",), "Ludhiana": ("Ludhiana",), "Kochi": ("Ernakulam",),
    "Thiruvananthapuram": ("Thiruvananthapuram",),
}


# ── Data ──────────────────────────────────────────────────────────────────────

def clean(rows: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Columns: date, district, market, variety, grade, tonnes, low, high, price."""
    log = {"rows": len(rows)}
    good = rows[rows.price > 0]
    log["price of zero or less"] = len(rows) - len(good)
    kept = good[(good.low <= good.price) & (good.price <= good.high)]
    log["usual price outside the range"] = len(good) - len(kept)

    kept = kept.sort_values(["district", "market", "variety", "grade", "date"]).reset_index(drop=True)
    series = ["district", "market", "variety", "grade"]
    by_date, before = kept.set_index("date").price, np.full(len(kept), np.nan)
    # Series by series: a grouped rolling() returns its rows in another order.
    # closed="left" uses only the days before this one.
    for mine in kept.groupby(series, sort=False).indices.values():
        before[mine] = by_date.iloc[mine].rolling(
            f"{OUTLIER_DAYS}D", closed="left", min_periods=OUTLIER_REPORTS).median()
    ratio = kept.price.to_numpy() / before
    wild = (ratio > OUTLIER_FACTOR) | (ratio < 1 / OUTLIER_FACTOR)
    log["far from the weeks before"] = int(wild.sum())
    kept = kept[~wild].copy()

    changed = kept.groupby(series, sort=False).price.diff().ne(0)
    run = changed.cumsum()
    kept["stale"] = kept.groupby(run).cumcount() >= STALE_REPORTS - 1
    log["rows left"] = len(kept)
    return kept, log


def _week_share(dates: pd.Series, period: tuple[str, str]) -> float:
    inside = dates[(dates >= period[0]) & (dates <= period[1])]
    return inside.dt.to_period("W").nunique() / len(pd.period_range(*period, freq="W"))


def choose_markets(rows: pd.DataFrame) -> dict[str, dict]:
    """One market for each region, chosen by completeness up to 2019 only."""
    chosen = {}
    for region, districts in DISTRICTS.items():
        for market, all_rows in rows[rows.district.isin(districts)].groupby("market"):
            train = all_rows[(all_rows.date >= TRAIN[0]) & (all_rows.date <= TRAIN[1])]
            if train.empty:
                continue
            variety, grade = train.groupby(["variety", "grade"]).date.nunique().idxmax()
            mine = all_rows[(all_rows.variety == variety) & (all_rows.grade == grade)]
            weeks, later = _week_share(mine.date, TRAIN), _week_share(mine.date, CHOOSE)
            tonnes = train[(train.variety == variety) & (train.grade == grade)].tonnes.median()
            if min(weeks, later) < MIN_WEEKS or tonnes < MIN_ARRIVALS_TONNES:
                continue
            if region not in chosen or tonnes > chosen[region]["tonnes"]:
                chosen[region] = {"market": market, "variety": variety, "grade": grade, "tonnes": round(float(tonnes), 1),
                                  "weeks_2014_2018": round(weeks, 2), "weeks_2019": round(later, 2)}
    return chosen


def price_table(rows: pd.DataFrame, markets: dict[str, dict], first: str, last: str) -> pd.DataFrame:
    """One row for each calendar day, one column for each region. Missing stays missing."""
    columns = {}
    for region, info in markets.items():
        mine = rows[rows.district.isin(DISTRICTS[region]) & (rows.market == info["market"])
                    & (rows.variety == info["variety"]) & (rows.grade == info["grade"])]
        columns[region] = mine.groupby("date").price.median()
    return pd.DataFrame(columns).reindex(pd.date_range(first, last))


def same_quality(prices: pd.DataFrame) -> pd.DataFrame:
    """Removes the permanent price difference between markets, measured in 2014-2018."""
    level = prices.loc[TRAIN[0]:TRAIN[1]].mean()
    return prices / level * level.mean()


# ── What was known, and what a sale really brought ────────────────────────────

def last_known(prices: np.ndarray) -> np.ndarray:
    """The newest price from the 7 days before each day, never from the day itself."""
    known = np.full_like(prices, np.nan)
    for age in range(PRICE_AGE_DAYS, 0, -1):      # newer prices overwrite older ones
        older = prices[:-age]
        known[age:] = np.where(np.isnan(older), known[age:], older)
    return known


def sale(prices: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The real price on each day or up to 2 days later, and the days waited."""
    price, waited = prices.copy(), np.zeros_like(prices)
    for days in range(1, SALE_WAIT_DAYS + 1):
        later = np.full_like(prices, np.nan)
        later[:-days] = prices[days:]
        use = np.isnan(price) & ~np.isnan(later)
        price[use], waited[use] = later[use], days
    return price, waited


# ── The test ──────────────────────────────────────────────────────────────────

def _best(values: np.ndarray, home_value: np.ndarray) -> np.ndarray:
    """The column with the highest value, or HOME. Missing values never win, and home wins a tie."""
    filled = np.where(np.isnan(values), -np.inf, values)
    top = filled.argmax(axis=1)
    return np.where(filled[np.arange(len(filled)), top] > home_value, top, HOME)


def replay(prices: pd.DataFrame, first: str, last: str, load_kg: float = 10_000, costs: Costs = Costs(),
           rules: tuple[str, ...] = tuple(RULES)) -> pd.DataFrame:
    """One row for each home region and day. Missing results are NaN, `<rule>_failed` holds the harsh version."""
    values, regions = prices.to_numpy(float), list(prices.columns)
    known_all, (sold_all, waited_all) = last_known(values), sale(values)
    inside = np.flatnonzero((prices.index >= first) & (prices.index <= last))
    training = (prices.index >= TRAIN[0]) & (prices.index <= TRAIN[1])
    parts = []
    for h, home in enumerate(regions):
        reach = [k for k, name in enumerate(regions)
                 if k != h and get_distance_between(home, name) <= MAX_DISTANCE_KM]
        if not reach:
            continue
        km = [get_distance_between(home, regions[k]) for k in reach]
        trucks = np.array([truck_per_100kg(distance, load_kg, costs) for distance in km])

        home_net = net_at_home(sold_all[:, h], waited_all[:, h], costs)
        real = np.full((len(values), len(reach)), np.nan)
        for j, k in enumerate(reach):             # the price of the arrival day
            days = travel_days(km[j], costs)
            real[:-days, j] = net_if_sent(sold_all[days:, k], km[j], load_kg, waited_all[days:, k], costs)

        known, known_home = known_all[:, reach], known_all[:, h]
        ready = [t for t in inside if not np.isnan(known_home[t]) and not np.isnan(home_net[t])
                 and not np.isnan(known[t]).all()]
        if not ready:
            continue
        ready = np.array(ready)
        expected = np.column_stack([net_if_sent(known[:, j], km[j], load_kg, 0, costs) for j in range(len(reach))])
        choice = {}
        if "A" in rules:
            choice["A"] = np.full(len(ready), HOME)
        if "B" in rules:
            both = training & ~np.isnan(home_net)
            gains = [np.nanmean((real[:, j] - home_net)[both]) if (both & ~np.isnan(real[:, j])).any() else -np.inf
                     for j in range(len(reach))]
            choice["B"] = np.full(len(ready), int(np.argmax(gains)) if max(gains) > 0 else HOME)
        if "C" in rules:
            choice["C"] = _best(known[ready], known_home[ready])
        if "D" in rules:
            choice["D"] = _best(known[ready] - trucks, known_home[ready])
        if "E" in rules:
            choice["E"] = _best(expected[ready], net_at_home(known_home[ready], 0, costs))
        if "H" in rules:
            choice["H"] = _best(real[ready], home_net[ready])

        frame = {"date": prices.index[ready], "home": home}
        for rule, picked in choice.items():
            result = np.where(picked == HOME, home_net[ready], real[ready, np.maximum(picked, 0)])
            frame[rule], frame[f"{rule}_to"] = result, [home if p == HOME else regions[reach[p]] for p in picked]
            frame[f"{rule}_failed"] = np.where(np.isnan(result), home_net[ready] - trucks[np.maximum(picked, 0)], result)
        if "F" in rules or "F2" in rules:
            place = {regions[k]: j for j, k in enumerate(reach)}
            first_choice, whole, split, split_failed = [], [], [], []
            for t in ready:
                plan = seven_factors.plan(home, "onion", known_home[t] / 100, {
                    regions[k]: known[t, j] / 100 for j, k in enumerate(reach) if not np.isnan(known[t, j])}, load_kg)
                target = plan[0][0] if plan else home
                first_choice.append(target)
                whole.append(real[t, place[target]] if plan else home_net[t])
                total = strict = home_net[t] * (load_kg - sum(kg for _, kg in plan)) / load_kg
                for region, kg in plan:           # a smaller load has a higher truck cost per 100 kg
                    j = place[region]
                    extra = truck_per_100kg(km[j], kg, costs) - trucks[j]
                    total += (real[t, j] - extra) * kg / load_kg
                    failed = home_net[t] - trucks[j]
                    strict += ((failed if np.isnan(real[t, j]) else real[t, j]) - extra) * kg / load_kg
                split.append(total)
                split_failed.append(strict)
            whole = np.array(whole)
            frame["F"], frame["F_to"], frame["F2"], frame["F2_failed"] = whole, first_choice, split, split_failed
            lost = np.array([home_net[t] - (trucks[place[to]] if to != home else 0) for t, to in zip(ready, first_choice)])
            frame["F_failed"] = np.where(np.isnan(whole), lost, whole)
        parts.append(pd.DataFrame(frame))
    return pd.concat(parts, ignore_index=True)


def difference(cases: pd.DataFrame, rule: str, other: str, block_days: int = 14, draws: int = 2000,
               failed: bool = False, seed: int = 20261231) -> dict:
    """Mean of rule minus other, with a 95% range from a block bootstrap over days."""
    a, b = (f"{name}_failed" if failed else name for name in (rule, other))
    gap = (cases[a] - cases[b]).rename("gap")
    use = gap.notna()
    by_day = gap[use].groupby(cases.date[use]).agg(["sum", "count"])
    by_day = by_day.reindex(pd.date_range(cases.date.min(), cases.date.max()), fill_value=0)
    total, count = by_day["sum"].to_numpy(), by_day["count"].to_numpy()
    n = len(total)
    starts = np.random.default_rng(seed).integers(0, n, size=(draws, int(np.ceil(n / block_days))))
    days = ((starts[:, :, None] + np.arange(block_days)) % n).reshape(draws, -1)[:, :n]
    means = total[days].sum(axis=1) / count[days].sum(axis=1)
    low, high = np.percentile(means, [2.5, 97.5])
    verdict = f"{rule} wins" if low > 0 else f"{other} wins" if high < 0 else "unclear"
    return {"mean": round(float(gap.mean()), 1), "low": round(float(low), 1), "high": round(float(high), 1),
            "cases": int(use.sum()), "left_out": int((~use).sum()), "result": verdict}


def summary(cases: pd.DataFrame) -> dict[str, dict]:
    """All rules on the same cases: those where every rule has a sale price."""
    rules = [rule for rule in RULES if rule in cases]
    same = cases.dropna(subset=rules)
    table = {}
    for rule in rules:
        gain = same[rule] - same["A"]
        table[rule] = {
            "rule": RULES[rule], "money_left": round(float(same[rule].mean()), 1),
            "against_home": round(float(gain.mean()), 1), "regret": round(float((same["H"] - same[rule]).mean()), 1),
            "worst_5_percent": round(float(gain[gain <= gain.quantile(0.05)].mean()), 1),
            "better_than_home": round(float((gain > 0).mean()), 3), "worse_than_home": round(float((gain < 0).mean()), 3),
        }
        if f"{rule}_to" in same:
            table[rule]["sent"] = round(float((same[f"{rule}_to"] != same.home).mean()), 3)
    return {"cases": len(same), "of": len(cases), "rules": table}


def variants(base: Costs = Costs()) -> dict[str, tuple[Costs, float]]:
    """The other cost values and loads from the plan."""
    change = lambda **values: (dataclasses.replace(base, **values), 10_000)  # noqa: E731
    return {
        **{f"commission {value:.0%}": change(commission=value) for value in (0.01, 0.05, 0.09)},
        **{f"truck x {value}": change(truck_factor=value) for value in (0.5, 0.75, 1.25, 1.5, 2)},
        **{f"handling Rs {value}": change(handling_per_100kg=value) for value in (9, 100)},
        **{f"market loss {value:.2%}": change(market_loss=value) for value in (0.0098, 0.0392)},
        **{f"road loss {value:.1%} a day": change(road_loss_per_day=value) for value in (0.005, 0.02)},
        "load 2 tonnes": (base, 2_000), "load 25 tonnes": (base, 25_000),
    }


def regions_used(markets: dict[str, dict]) -> dict[str, int]:
    """How many other markets each region can reach."""
    return {home: sum(other != home and get_distance_between(home, other) <= MAX_DISTANCE_KM for other in markets)
            for home in markets if home in REGIONS}
