"""The price test must be fair: no later prices, the right costs, and the app's own ranking."""

import numpy as np
import pandas as pd
import pytest

from ml import price_test as test
from ml import seven_factors
from scripts import run_price_test
from services.net_return_service import Costs, cheapest_truck, net_at_home, net_if_sent, travel_days, truck_per_100kg
from services.region_service import get_distance_between

REGIONS_USED = ["Pune", "Aurangabad", "Surat", "Nagpur"]


def random_prices(days=400, first="2018-06-01", missing=0.2, seed=1):
    rng = np.random.default_rng(seed)
    table = 1500 + 200 * rng.standard_normal((days, len(REGIONS_USED))).cumsum(axis=0) / 5
    table[rng.random(table.shape) < missing] = np.nan
    return pd.DataFrame(table.clip(200), index=pd.date_range(first, periods=days), columns=REGIONS_USED)


def report(date, price, market="M", variety="Red", low=None, high=None, tonnes=50.0, district="Pune"):
    return {"date": pd.Timestamp(date), "district": district, "market": market, "variety": variety, "grade": "FAQ",
            "tonnes": tonnes, "low": price if low is None else low, "high": price if high is None else high, "price": price}


# ── The formula ───────────────────────────────────────────────────────────────

def test_the_formula_by_hand():
    """5,000 kg over 150 km of road, Rs 20 at home and Rs 22 there, medium truck: the example of the report."""
    costs = Costs(handling_per_100kg=0, market_loss=0.0325, road_loss_per_day=0.02, road_factor=1)
    home, away = net_at_home(2000, 0, costs), net_if_sent(2200, 150, 5000, 0, costs)
    assert cheapest_truck(5000) == "medium"
    assert truck_per_100kg(150, 5000, costs) == pytest.approx(105)
    assert (away - home) * 50 == pytest.approx(1768, abs=1)


def test_every_cost_lowers_the_result():
    base = net_if_sent(2000, 300, 10_000)
    for change in ({"commission": 0.09}, {"truck_factor": 2}, {"handling_per_100kg": 100}, {"market_loss": 0.04},
                   {"road_loss_per_day": 0.02}, {"road_factor": 1.5}):
        assert net_if_sent(2000, 300, 10_000, 0, Costs(**change)) < base, change
    assert net_if_sent(2000, 300, 10_000, waited_days=2) < base


@pytest.mark.parametrize("km, days", [(10, 1), (307, 1), (308, 2), (500, 2)])
def test_travel_days(km, days):
    assert travel_days(km) == days


# ── Cleaning ──────────────────────────────────────────────────────────────────

def test_cleaning_removes_faults_and_counts_them():
    rows = [report(f"2018-01-{day:02}", 1000) for day in range(1, 11)]
    rows += [report("2018-01-11", 0), report("2018-01-12", 1000, low=1100, high=1200), report("2018-01-13", 10_000),
             report("2018-01-14", 1900)]
    kept, log = test.clean(pd.DataFrame(rows))
    assert log == {"rows": 14, "price of zero or less": 1, "usual price outside the range": 1,
                   "far from the weeks before": 1, "rows left": 11}
    assert 1900 in set(kept.price)                       # a real jump stays
    assert kept.stale.tolist() == [False] * 4 + [True] * 6 + [False]


def test_cleaning_does_not_use_later_prices():
    rows = pd.DataFrame([report(day, 1000 + number) for number, day in enumerate(pd.date_range("2018-01-01", periods=60))])
    changed = rows.copy()
    changed.loc[40:, ["price", "low", "high"]] = 90_000
    early = lambda table: test.clean(table)[0].query("date < '2018-02-10'").reset_index(drop=True)  # noqa: E731
    pd.testing.assert_frame_equal(early(rows), early(changed))


def test_each_price_is_compared_with_its_own_series():
    """Found after the first final run: the medians were given to the rows of other series."""
    days, rng, series = pd.date_range("2018-01-01", periods=40), np.random.default_rng(5), []
    for number, (market, variety) in enumerate([("B", "Red"), ("A", "White"), ("B", "Big"), ("A", "Red"), ("C", "Big")]):
        start, level = [9, 0, 5, 2, 7][number], 300 * 4 ** number
        table = pd.DataFrame([report(day, level + rng.integers(0, 50), market, variety) for day in days[start:]])
        table.loc[20, ["price", "low", "high"]] = level * 6
        series.append(table)
    together, log = test.clean(pd.concat(series).sample(frac=1, random_state=1))
    alone = pd.concat([test.clean(table)[0] for table in series])
    assert log["far from the weeks before"] == 5
    order = ["market", "variety", "date"]
    pd.testing.assert_frame_equal(together.sort_values(order).reset_index(drop=True), alone.sort_values(order).reset_index(drop=True))


def test_markets_are_chosen_without_the_final_years():
    days = pd.date_range("2014-01-01", "2019-12-31")
    rows = [report(day, 1000, "Big", tonnes=500) for day in days[::3]] + [report(day, 1000, "Small", tonnes=20) for day in days[::3]]
    rows += [report(day, 1000, "Tiny", tonnes=1) for day in days[::3]] + [report(day, 1000, "Gaps", tonnes=900) for day in days[::20]]
    kept, _ = test.clean(pd.DataFrame(rows))
    assert test.choose_markets(kept)["Pune"]["market"] == "Big"
    later = pd.DataFrame([report(day, 1000, "Small", tonnes=9000) for day in pd.date_range("2020-01-01", "2024-12-31")])
    assert test.choose_markets(test.clean(pd.concat([pd.DataFrame(rows), later]))[0])["Pune"]["market"] == "Big"


# ── No later prices ───────────────────────────────────────────────────────────

def test_known_prices_are_from_earlier_days_only():
    prices = np.array([[1.0], [np.nan], [3.0]] + [[np.nan]] * 9)
    assert np.nan_to_num(test.last_known(prices)[:, 0]).tolist() == [0, 1, 1, 3, 3, 3, 3, 3, 3, 3, 0, 0]


def test_a_sale_uses_the_next_price_within_two_days():
    price, waited = test.sale(np.array([[1.0], [np.nan], [np.nan], [np.nan], [5.0]]))
    assert np.nan_to_num(price[:, 0]).tolist() == [1, 0, 5, 5, 5]
    assert waited[:, 0].tolist() == [0, 0, 2, 1, 0]


def test_decisions_do_not_change_with_later_prices():
    prices = random_prices()
    cut = pd.Timestamp("2019-03-01")
    later = prices.copy()
    later.loc[cut:] = later.loc[cut:].to_numpy() * 3 + 500
    rules = ("A", "C", "D", "E", "F")                    # B learns from 2018, H knows the future on purpose
    one, two = (test.replay(table, "2019-01-01", str(cut.date()), rules=rules) for table in (prices, later))
    both = one.merge(two, on=["date", "home"], suffixes=("", "_new"))
    assert len(both) > 100
    for rule in "CDEF":
        assert (both[f"{rule}_to"] == both[f"{rule}_to_new"]).all(), rule


def test_the_sale_is_on_the_arrival_day():
    prices = random_prices(missing=0)
    cases = test.replay(prices, "2019-02-01", "2019-02-28", rules=("A", "E", "F", "H"))
    case = cases[(cases.H_to != cases.home)].iloc[0]
    km = get_distance_between(case.home, case.H_to)
    arrival = case.date + pd.Timedelta(days=travel_days(km))
    assert case.H == pytest.approx(net_if_sent(prices.loc[arrival, case.H_to], km, 10_000))
    assert case.A == pytest.approx(net_at_home(prices.loc[case.date, case.home]))


# ── The rules ─────────────────────────────────────────────────────────────────

def test_nobody_beats_the_known_future_and_all_pay_the_same_costs():
    cases = test.replay(random_prices(), "2019-01-01", "2019-06-30")
    for rule in "ABCDEF":
        gap = (cases.H - cases[rule]).dropna()
        assert len(gap) and gap.min() > -1e-6, rule
    split = (cases.H - cases.F2).dropna()                # a split load pays more for its trucks, never less
    assert split.min() > -1e-6


def test_equal_prices_mean_that_the_load_stays_at_home():
    prices = random_prices(missing=0)
    prices[:] = 1500.0
    cases = test.replay(prices, "2019-01-01", "2019-01-31")
    for rule in ("B", "C", "D", "E", "F", "H"):
        assert (cases[f"{rule}_to"] == cases.home).all(), rule


def test_the_former_ranking_is_kept_as_it_was():
    """These plans come from the ranking that the app had when the price test was run."""
    known = {"Aurangabad": 11.0, "Surat": 17.0, "Nagpur": 14.0}
    plans = {kilograms: seven_factors.plan("Pune", "onion", 10.0, known, kilograms) for kilograms in (2_000, 10_000, 25_000)}
    assert plans == {2_000: [("Surat", 2000)], 10_000: [("Surat", 10_000)], 25_000: [("Surat", 9222.8)]}


def test_the_app_follows_the_rule_that_won(monkeypatch):
    """The suggestion of the app must be the choice of rule E for the same prices."""
    import asyncio

    from services import market_ranking_service as ranking

    async def nothing(*args, **kwargs):
        return []

    async def clear(origin, places, crop):
        return {name: {"score": 100, "level": "LOW", "reason": "", "timing": ""} for name in places}

    for store, name in ((ranking.listing_store, "totals"), (ranking.shipment_store, "on_the_way"),
                        (ranking.user_store, "brokers"), (ranking.supply_history_service, "get_supply_history")):
        monkeypatch.setattr(store, name, nothing)
    monkeypatch.setattr(ranking, "assess_routes", clear)
    monkeypatch.setattr(ranking, "REGIONS", {name: test.REGIONS[name] for name in REGIONS_USED})

    prices, answers = random_prices(missing=0), set()
    for load_kg in (2_000, 10_000, 25_000):
        cases = test.replay(prices, "2018-07-01", "2019-06-30", load_kg, rules=("A", "E"))
        for case in cases.iloc[::23].itertuples():
            known = prices.loc[case.date - pd.Timedelta(days=1)]
            monkeypatch.setattr(ranking, "region_price", lambda region, *rest: {"price_per_kg": known[region] / 100, "source": ""})
            app = asyncio.run(ranking.rank_destinations(case.home, "onion", load_kg, "nobody", cheapest_truck(load_kg)))
            assert (app["suggestion"] or case.home) == case.E_to
            answers.add(app["suggestion"])
    assert None in answers and len(answers) >= 3          # both kinds of answers were compared


# ── The 95% range ─────────────────────────────────────────────────────────────

def test_the_range_finds_a_difference_and_doubts_noise():
    days = pd.date_range("2019-01-01", periods=365)
    noise = np.random.default_rng(3).normal(0, 50, 365)
    cases = pd.DataFrame({"date": days, "F": noise, "E": 0.0, "A": noise - 40})
    assert test.difference(cases, "F", "E")["result"] == "unclear"
    assert test.difference(cases, "F", "A") == {"mean": 40.0, "low": 40.0, "high": 40.0, "cases": 365, "left_out": 0, "result": "F wins"}
    cases.loc[:9, "F"] = np.nan
    assert test.difference(cases, "F", "E")["left_out"] == 10


def test_the_final_years_open_only_once(tmp_path, monkeypatch):
    first, final = tmp_path / "first.json", tmp_path / "final.json"
    monkeypatch.setattr(run_price_test, "FIRST_RESULT", first)
    monkeypatch.setattr(run_price_test, "FINAL_RESULT", final)
    monkeypatch.setattr(run_price_test, "load", lambda last: pytest.fail("the data must not be read"))
    monkeypatch.setattr("sys.argv", ["run_price_test.py", "--final"])
    with pytest.raises(SystemExit, match="up to 2019 first"):
        run_price_test.main()
    first.write_text("{}")
    final.write_text("{}")
    with pytest.raises(SystemExit, match="already opened"):
        run_price_test.main()
