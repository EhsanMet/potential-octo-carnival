# ADR 0001 — Server-rendered Flask forms, validated on the server

- **Status:** Accepted
- **Date:** 2026-10-01
- **Related:** [ticket 001](../tickets/001-building-characteristics-form/ticket.md),
  [spec 001](../tickets/001-building-characteristics-form/spec.md),
  [spec 004](../tickets/004-link-forms-session/spec.md)

## Context

Ticket 001 first asked for a front-end-only form: inline, real-time validation on each field,
the data held in memory, and no backend. While writing the spec, the inputs changed (area in m²,
building age instead of year built, German postal codes only, windows type added), and we had to
decide how the app itself is built before writing any code.

The MVP needs data from two forms (building and bill) that a later step uses together to suggest
improvements. Whatever we choose has to check the inputs reliably and be easy to test as the
rules change.

## Decision

Build the app as a small Flask app with server-rendered HTML forms (Jinja templates, no
JavaScript). Each form is submitted with a normal POST. The server parses and validates every
field and renders the page again with an error per field, or with a confirmation message.

The validation rules live in plain Python functions in `app/validators/`, separate from the
Flask routes.

## Alternatives considered

- **Front-end-only form with JavaScript validation (the original ticket 001 wording).** It gives
  feedback while the user types, but the rules would live in the browser. Anything that later
  uses the data on the server would need the same rules again, and testing them would need a
  JavaScript test setup next to the Python one.
- **Flask with JavaScript validation on top.** The best experience for the user, but it means
  writing and keeping two copies of every rule in sync. That's too much for a first slice.

## Consequences

- **Good:** there's one copy of each rule, in Python. The validators are unit-tested with
  pytest without a browser (`tests/test_building_validators.py`, `tests/test_bill_validators.py`),
  and the routes are tested with Flask's test client (`tests/test_app.py`).
- **Good:** the server can do things the browser can't do on its own, like looking up the postal
  code with Zippopotam.us and blocking unknown codes (`app/services/postal_lookup.py`).
- **Good:** deploying is simple. It's a single Python process, run with gunicorn on Render.
- **Good:** the two forms can share data through Flask's signed session cookie, with no database
  ([ticket 004](../tickets/004-link-forms-session/ticket.md)). Because validation already runs
  on the server, later steps can run the same validators again on session values instead of
  trusting the cookie.
- **Bad:** there's no real-time feedback. The user only sees errors after pressing Save, and
  each check is a full page reload.
- **Bad:** each save needs a round trip to the server, and the postal-code lookup adds up to a
  few seconds when Zippopotam is slow.
- **Revisit if:** user testing shows people struggling with errors that only appear after
  saving. In that case, add JavaScript hints on top and keep the server as the source of truth.
