# ADR 0002 — Use static GEG and Heizspiegel reference tables instead of a heat-loss physics model or live database

- **Status:** Accepted
- **Date:** 2026-11-29
- **Related:** [ADR 0001](0001-server-rendered-flask-forms.md),
  [spec 004](../tickets/004-link-forms-session/spec.md), `app/services/benchmark.py`

## Context

The MVP's promise is to tell people how efficient their home is and what would lower their bill.
The original roadmap had a step that modelled heat loss through walls, roof and windows,
calibrated to the bill, to drive renovation suggestions.

That model needs the building's geometry and fabric: wall and roof areas, insulation thickness
and U-values. The MVP collects none of that. It only has the living area, building age, postal
code, heating type and window type, plus one energy bill. There's also no live building database
to fill the gaps. Guessing the missing values would produce precise-looking numbers with no real
basis, and the physics numbers we were offered during planning had no sources.

## Decision

For v1, drop the heat-loss physics model and the renovation suggestion engine. Instead, benchmark
the bill against two published reference tables:

- **GEG energy class (A+ to H)** from GEG § 86, Anlage 10. The bill's consumption is scaled to a
  year and divided by the building's floor area, $A_N = 1.2 \times A_{\text{Wohn}}$, as GEG § 82
  Abs. 2 allows when only the living area is known.
- **Comparison with the German average** from the pinned co2online Heizspiegel 2026 (billing year
  2025, 250–500 m² band) for each heating type. Here the living area $A_{\text{Wohn}}$ is used
  directly, as in the Heizspiegel's own method.

Both tables live as constants in `app/services/benchmark.py`, next to pure functions that are
unit-tested on their own. The results page shows them with clear warnings and an orientation-only
disclaimer.

**Scope note:** `postal_code`, `building_age` and `window_type` stay validated and stored, but the
benchmark doesn't use them yet. They're kept for planned v2 features: a climate correction by
postal code (DWD climate factors) and retrofit guidance.

## Alternatives considered

- **A simple heat-loss model calibrated to the bill.** It could suggest specific renovations, but
  it needs inputs we don't collect. With guessed U-values and areas, the output would look exact
  while resting on assumptions nobody checked.
- **A live database or API** (for example, building data or yearly averages fetched at runtime).
  None is freely available for this, and it would add a dependency that can fail, like the
  postal-code lookup already does.

## Consequences

- **Good:** every number on the results page can be traced to a formula and a published table.
- **Good:** the logic is a handful of pure functions with boundary tests (`tests/test_benchmark.py`).
- **Good:** no new runtime dependency and no new input fields.
- **Bad:** there are no renovation suggestions in v1. The page points to the Verbraucherzentrale
  and the dena list of energy advisers instead.

## Known limitations

- **No climate correction.** A mild or a cold year shifts the result. The official consumption
  certificate corrects for this with DWD climate factors; v2 could too, using the postal code.
- **Occupant behaviour.** Consumption reflects how many people live there and how warm they keep
  it, not only the building.
- **Domestic hot water.** The result assumes the bill covers heating and hot water. If hot water
  uses a different energy carrier, it's missing. An electricity bill may also include household
  appliances unless it comes from a separate heating meter.
- **Apartment vs whole building.** The GEG class and the Heizspiegel band describe whole
  buildings. A single flat's bill, or a house outside the 250–500 m² band, can differ from them.
- **Pinned reference year.** The Heizspiegel values are for billing year 2025 and must be updated
  by hand each year. They were copied from the feature brief and should be checked against the
  published Heizspiegel 2026 table before they're relied on.
