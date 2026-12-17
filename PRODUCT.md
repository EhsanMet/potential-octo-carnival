# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Homeowners and tenants in Germany whose heating bill feels expensive and who can't compare the
options (new windows, insulation, a heat pump) well enough to judge whether their home is
efficient. They have their yearly energy bill at hand and want a quick orientation, without an
account and without uploading anything.

## Product Purpose

Turns one energy bill and a few facts about the building into an orientation: the building's GEG
energy class (A+ to H), a comparison with the German average for its heating type (co2online
Heizspiegel 2026), and the yearly and monthly cost and price per kWh.

Success means the user understands whether their consumption and cost are normal for their home.
No further action is expected of them.

## Positioning

Every number can be traced to the user's own bill, a stated formula and a published reference
table (GEG § 86, Anlage 10; co2online Heizspiegel), instead of a guessed physics model
(ADR 0002). The app is open about its limits: it gives an orientation, not an official
Energieausweis.

## Operating Context

- Three steps: building form (`/`), utility bill form (`/bill`), results (`/results`). "Next"
  saves each form and moves on to the next step.
- Bill figures are typed in by hand from the printed bill.
- Data lives only in a signed session cookie. There are no accounts and no database.
- A finished course project (ReDI School, "Coding with AI", autumn 2026), deployed on Render's
  free plan. No further development is planned.

## Capabilities and Constraints

- Germany only. Postal codes are checked with Zippopotam.us, with a local format check as backup.
- Building inputs: postal code, living area (1–499 m²), building age (0–299 years), heating type
  (Gas, Oil, District heating, Heat pump, Electric, Wood/pellets, Other), windows (1, 2 or 3
  layers).
- Bill inputs: energy carrier, billing period (6 months to 3 years), consumption in kWh, total
  cost in €.
- Server-rendered Flask and Jinja, no JavaScript; all validation runs on the server (ADR 0001).
- No bill upload (fragile parsing, personal data).
- No renovation suggestions and no climate correction (ADR 0002).
- Interface language: English only for now.
- Terminology: the GEG class uses A_N = 1.2 × living area; the Heizspiegel comparison uses the
  living area directly; a bill whose carrier doesn't match the heating type is "Not comparable".

## Evidence on Hand

- The live app: https://potential-octo-carnival.onrender.com/
- A screenshot of the saved building form: `docs/Screenshot.png`.
- ADR 0001 and ADR 0002 in `docs/adr/`, ticket specs in `docs/tickets/`, 241 automated tests.
- The Heizspiegel averages in `app/services/benchmark.py` were copied from a feature brief and
  have not been checked against the published table. Don't present them as verified.
- There are no user testimonials, usage data or user research. Don't invent any.

## Product Principles

1. **Understanding over advice.** Show where the home stands; don't prescribe renovations.
2. **Traceable numbers.** Every figure comes from the user's bill, a stated formula and a cited
   table.
3. **Honest limits, stated up front.** Warn about short bills, mismatched energy carriers and
   electricity bills; call the result an orientation, not a certificate.
4. **Low effort, nothing stored.** Three short forms, no account, nothing uploaded or kept on a
   server.
5. **Useful to tenants and owners alike.** The result must make sense to someone who can't
   renovate.
