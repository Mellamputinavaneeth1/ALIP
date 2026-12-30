"""Checks the calculations behind the demand analysis module."""

from services.price_trajectory_service import compute_price_trajectory
from services.seasonal_context_service import get_seasonal_context
from services.shipment_service import calculate_transport_cost
from services.supply_history_service import compute_zscore
from services.urgency_service import compute_urgency


def test_transport_rates():
    assert calculate_transport_cost(200, 500, "small")["total_cost"] == 5000
    assert calculate_transport_cost(200, 500, "medium")["total_cost"] == 7000
    assert calculate_transport_cost(200, 500, "large")["total_cost"] == 10000


def test_large_oversupply_is_urgent():
    assert compute_urgency(2.04, 2.8, "rapidly_increasing", "rice", 3)["score"] >= 7


def test_perishable_crop_is_more_urgent():
    tomato = compute_urgency(1.0, 0, "stable", "tomato")
    rice = compute_urgency(1.0, 0, "stable", "rice")
    assert tomato["perishability_tier"] == 1
    assert tomato["score"] == 2 * rice["score"]


def test_extreme_supply_is_critical():
    history = [500, 520, 510, 530, 515, 525, 540, 520, 510, 530]
    assert compute_zscore(history, 1400)["anomaly_level"] == "critical"


def test_zscore_needs_seven_records():
    assert compute_zscore([500] * 6, 1400)["sufficient_data"] is False


def test_price_falls_but_not_below_floor():
    prices = compute_price_trajectory("tomato", 30, 10.0)["day_prices"]
    assert prices[0] == 30
    assert prices == sorted(prices, reverse=True)
    assert prices[-1] == 9.0  # 30% of the base price


def test_growing_supply_in_peak_month_does_not_self_correct():
    result = get_seasonal_context("rice", "rapidly_increasing", "Hyderabad", month=10)
    assert result["is_peak_month"]
    assert not result["self_correction_likely"]
