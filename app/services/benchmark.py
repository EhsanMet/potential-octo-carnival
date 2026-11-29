"""Energy benchmark: turn a bill into yearly figures and compare them with reference tables.

Only pure functions, no Flask, so every rule can be unit-tested on its own. The result is an
orientation, not an Energieausweis: there's no climate correction, and the consumption reflects
how people live in the building as well as the building itself (see ADR 0002).
"""

from dataclasses import dataclass
from datetime import date

# Bills shorter than about 11 months are distorted by seasonal heating demand, so the result
# gets a warning. The bill form already rejects anything under 6 months.
SHORT_PERIOD_DAYS = 330

# GEG § 82 Abs. 2: when only the living area is known, the building's floor area (A_N) is taken
# as 1.2 × the living area. Only the GEG class uses A_N; the Heizspiegel uses the living area.
AN_FACTOR = 1.2

# GEG § 86, Anlage 10: the upper limit of each class in kWh per m² A_N per year. Above the
# last limit, the class is H.
GEG_CLASS_LIMITS = [
    (30, "A+"),
    (50, "A"),
    (75, "B"),
    (100, "C"),
    (130, "D"),
    (160, "E"),
    (200, "F"),
    (250, "G"),
]
GEG_CLASSES = [label for _, label in GEG_CLASS_LIMITS] + ["H"]

# co2online Heizspiegel für Deutschland 2026 (billing year 2025), 250–500 m² multi-family band,
# kWh per m² living area per year, space heating and hot water. Pinned: update once a year.
AVG_KWH_PER_M2 = {
    "Gas": 120.0,
    "Oil": 128.0,
    "District heating": 103.0,
    "Heat pump": 31.0,
    "Wood/pellets": 116.0,
}

# The energy carrier a bill must show to describe each heating type. "Other" has no entry, so
# it's never comparable.
CARRIER_FOR_HEATING = {
    "Gas": "Gas",
    "Oil": "Oil",
    "District heating": "District heating",
    "Wood/pellets": "Wood/pellets",
    "Heat pump": "Electricity",
    "Electric": "Electricity",
}


@dataclass(frozen=True)
class Annualized:
    days: int
    annual_kwh: float
    annual_cost_eur: float
    monthly_cost_eur: float
    price_ct_per_kwh: float | None
    is_short_period: bool


@dataclass(frozen=True)
class BenchmarkResult:
    annualized: Annualized
    is_comparable: bool
    is_electric_heating: bool
    geg_kwh_per_m2: float | None
    geg_class: str | None
    living_area_kwh_per_m2: float | None
    peer_avg_kwh_per_m2: float | None
    diff_percent: float | None


def billing_days(start_date: date, end_date: date) -> int:
    # Both days count, the same as the bill form's period check: 01.01.–31.12. is 365 days.
    return (end_date - start_date).days + 1


def annualize(consumption_kwh: float, total_cost_eur: float, days: int) -> Annualized:
    if days <= 0:
        raise ValueError("The billing period must be at least one day.")
    annual_cost_eur = total_cost_eur * 365 / days
    return Annualized(
        days=days,
        annual_kwh=consumption_kwh * 365 / days,
        annual_cost_eur=annual_cost_eur,
        monthly_cost_eur=annual_cost_eur / 12,
        price_ct_per_kwh=total_cost_eur / consumption_kwh * 100 if consumption_kwh > 0 else None,
        is_short_period=days < SHORT_PERIOD_DAYS,
    )


def is_comparable(heating_type: str, energy_carrier: str) -> bool:
    return CARRIER_FOR_HEATING.get(heating_type) == energy_carrier


def is_electric_heating(heating_type: str, energy_carrier: str) -> bool:
    # A heat pump runs on electricity too: either way, the bill may include the household's
    # appliances unless it comes from a separate heating meter.
    return is_comparable(heating_type, energy_carrier) and energy_carrier == "Electricity"


def geg_class(kwh_per_m2: float) -> str:
    for limit, label in GEG_CLASS_LIMITS:
        if kwh_per_m2 <= limit:
            return label
    return "H"


def heizspiegel_comparison(
    heating_type: str, living_area_kwh_per_m2: float
) -> tuple[float | None, float | None]:
    """Return the Heizspiegel average for this heating type and how far the home is from it, in %."""
    peer_avg = AVG_KWH_PER_M2.get(heating_type)
    if peer_avg is None:
        return None, None
    return peer_avg, (living_area_kwh_per_m2 - peer_avg) / peer_avg * 100


def compute_benchmark(
    living_area: float,
    heating_type: str,
    energy_carrier: str,
    start_date: date,
    end_date: date,
    consumption_kwh: float,
    total_cost_eur: float,
) -> BenchmarkResult:
    if living_area <= 0:
        raise ValueError("The living area must be more than 0 m².")
    annualized = annualize(consumption_kwh, total_cost_eur, billing_days(start_date, end_date))
    comparable = is_comparable(heating_type, energy_carrier)

    geg_kwh_per_m2 = geg_label = living_area_kwh_per_m2 = peer_avg = diff_percent = None
    if comparable:
        geg_kwh_per_m2 = annualized.annual_kwh / (living_area * AN_FACTOR)
        geg_label = geg_class(geg_kwh_per_m2)
        living_area_kwh_per_m2 = annualized.annual_kwh / living_area
        peer_avg, diff_percent = heizspiegel_comparison(heating_type, living_area_kwh_per_m2)

    return BenchmarkResult(
        annualized=annualized,
        is_comparable=comparable,
        is_electric_heating=is_electric_heating(heating_type, energy_carrier),
        geg_kwh_per_m2=geg_kwh_per_m2,
        geg_class=geg_label,
        living_area_kwh_per_m2=living_area_kwh_per_m2,
        peer_avg_kwh_per_m2=peer_avg,
        diff_percent=diff_percent,
    )
