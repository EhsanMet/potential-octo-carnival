from datetime import date

import pytest

from services.benchmark import (
    AVG_KWH_PER_M2,
    annualize,
    billing_days,
    compute_benchmark,
    geg_class,
    heizspiegel_comparison,
    is_comparable,
    is_electric_heating,
)


# GEG § 86, Anlage 10: each limit belongs to its own class; just above it is the next class.
@pytest.mark.parametrize(
    "kwh_per_m2, expected",
    [
        (0, "A+"),
        (30, "A+"),
        (30.01, "A"),
        (50, "A"),
        (50.01, "B"),
        (75, "B"),
        (75.01, "C"),
        (100, "C"),
        (100.01, "D"),
        (130, "D"),
        (130.01, "E"),
        (160, "E"),
        (160.01, "F"),
        (200, "F"),
        (200.01, "G"),
        (250, "G"),
        (250.01, "H"),
        (1000, "H"),
    ],
)
def test_geg_class_boundaries(kwh_per_m2, expected):
    assert geg_class(kwh_per_m2) == expected


# Both days of the billing period count, like the bill form's own check.
@pytest.mark.parametrize(
    "start, end, expected",
    [
        (date(2025, 1, 1), date(2025, 12, 31), 365),
        (date(2024, 1, 1), date(2024, 12, 31), 366),
        (date(2025, 1, 1), date(2025, 1, 1), 1),
        (date(2025, 1, 2), date(2025, 1, 1), 0),
    ],
)
def test_billing_days_counts_both_days(start, end, expected):
    assert billing_days(start, end) == expected


@pytest.mark.parametrize(
    "days, expected_kwh, expected_cost",
    [
        (180, 6000 * 365 / 180, 900 * 365 / 180),
        (365, 6000, 900),
        (730, 3000, 450),
    ],
)
def test_annualize_scales_to_365_days(days, expected_kwh, expected_cost):
    result = annualize(consumption_kwh=6000, total_cost_eur=900, days=days)
    assert result.days == days
    assert result.annual_kwh == pytest.approx(expected_kwh)
    assert result.annual_cost_eur == pytest.approx(expected_cost)
    assert result.monthly_cost_eur == pytest.approx(expected_cost / 12)


@pytest.mark.parametrize("days, expected", [(180, True), (329, True), (330, False), (365, False)])
def test_short_period_threshold(days, expected):
    assert annualize(12000, 1200, days).is_short_period is expected


@pytest.mark.parametrize("days", [0, -5])
def test_annualize_rejects_empty_period(days):
    with pytest.raises(ValueError):
        annualize(12000, 1200, days)


def test_price_per_kwh_in_cents():
    assert annualize(15000, 1800, 365).price_ct_per_kwh == pytest.approx(12.0)


def test_price_per_kwh_is_none_without_consumption():
    result = annualize(0, 1800, 365)
    assert result.price_ct_per_kwh is None
    assert result.annual_kwh == 0


def test_zero_cost_gives_zero_price_and_cost():
    result = annualize(15000, 0, 365)
    assert result.price_ct_per_kwh == 0
    assert result.annual_cost_eur == 0
    assert result.monthly_cost_eur == 0


@pytest.mark.parametrize(
    "heating_type, energy_carrier, expected",
    [
        ("Gas", "Gas", True),
        ("Oil", "Oil", True),
        ("District heating", "District heating", True),
        ("Wood/pellets", "Wood/pellets", True),
        ("Heat pump", "Electricity", True),
        ("Electric", "Electricity", True),
        ("Gas", "Electricity", False),
        ("Oil", "Gas", False),
        ("Heat pump", "Gas", False),
        ("Electric", "Gas", False),
        ("District heating", "Wood/pellets", False),
        ("Other", "Other", False),
        ("Other", "Gas", False),
        ("Gas", "Other", False),
    ],
)
def test_heating_type_and_carrier_compatibility(heating_type, energy_carrier, expected):
    assert is_comparable(heating_type, energy_carrier) is expected


@pytest.mark.parametrize(
    "heating_type, energy_carrier, expected",
    [
        ("Electric", "Electricity", True),
        ("Heat pump", "Electricity", True),
        ("Gas", "Gas", False),
        ("Electric", "Gas", False),
        ("Gas", "Electricity", False),
    ],
)
def test_electric_heating_flag(heating_type, energy_carrier, expected):
    assert is_electric_heating(heating_type, energy_carrier) is expected


@pytest.mark.parametrize(
    "living_kwh_per_m2, expected_diff",
    [(132.0, 10.0), (108.0, -10.0), (120.0, 0.0)],
)
def test_heizspiegel_comparison_for_gas(living_kwh_per_m2, expected_diff):
    peer_avg, diff = heizspiegel_comparison("Gas", living_kwh_per_m2)
    assert peer_avg == AVG_KWH_PER_M2["Gas"] == 120.0
    assert diff == pytest.approx(expected_diff)


@pytest.mark.parametrize("heating_type", ["Electric", "Other"])
def test_heizspiegel_comparison_without_average(heating_type):
    assert heizspiegel_comparison(heating_type, 100.0) == (None, None)


def test_compute_benchmark_comparable_gas_home():
    # 15,000 kWh over a full year for 100 m² living area (A_N = 120 m²).
    result = compute_benchmark(
        living_area=100,
        heating_type="Gas",
        energy_carrier="Gas",
        start_date=date(2025, 1, 1),
        end_date=date(2025, 12, 31),
        consumption_kwh=15000,
        total_cost_eur=1800,
    )
    assert result.is_comparable is True
    assert result.is_electric_heating is False
    assert result.annualized.annual_kwh == pytest.approx(15000)
    assert result.geg_kwh_per_m2 == pytest.approx(125.0)
    assert result.geg_class == "D"
    assert result.living_area_kwh_per_m2 == pytest.approx(150.0)
    assert result.peer_avg_kwh_per_m2 == 120.0
    assert result.diff_percent == pytest.approx(25.0)


def test_compute_benchmark_not_comparable_still_annualizes():
    result = compute_benchmark(100, "Gas", "Electricity", date(2025, 1, 1), date(2025, 12, 31), 4000, 1200)
    assert result.is_comparable is False
    assert result.annualized.annual_kwh == pytest.approx(4000)
    assert result.annualized.price_ct_per_kwh == pytest.approx(30.0)
    assert result.geg_kwh_per_m2 is None
    assert result.geg_class is None
    assert result.living_area_kwh_per_m2 is None
    assert result.peer_avg_kwh_per_m2 is None
    assert result.diff_percent is None


def test_compute_benchmark_electric_heating_has_class_but_no_average():
    result = compute_benchmark(100, "Electric", "Electricity", date(2025, 1, 1), date(2025, 12, 31), 7200, 2520)
    assert result.is_comparable is True
    assert result.is_electric_heating is True
    assert result.geg_kwh_per_m2 == pytest.approx(60.0)  # 7200 kWh / (1.2 × 100 m²)
    assert result.geg_class == "B"
    assert result.peer_avg_kwh_per_m2 is None
    assert result.diff_percent is None


def test_compute_benchmark_rejects_zero_area():
    with pytest.raises(ValueError):
        compute_benchmark(0, "Gas", "Gas", date(2025, 1, 1), date(2025, 12, 31), 15000, 1800)
