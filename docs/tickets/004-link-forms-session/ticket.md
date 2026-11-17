# 004 — Link the building form and the bill form

## Scope

When the building form or the bill form is saved successfully, keep its values in the user's
browser session. When the user opens a form again, it is filled in with the saved values.

No results page and no calculations in this ticket.

## Why this scope

The assessment (energy use per m², efficiency class, suggestions) needs the area from the building
form and the consumption from the bill at the same time. Today the two pages share no data, so
this is the first step before any physics. It is kept separate from the benchmark ticket so each
step stays small.

## Open assumptions — confirm before building

- A Flask session (signed cookie) is enough; no database. Nothing personal is stored on the
  server, and Render's free disk is wiped on every deploy anyway.
- The data is gone when the user clears cookies or uses another device. That is accepted for now.
