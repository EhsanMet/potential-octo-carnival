# Link the Forms via the Session — Spec

## Overview

This feature keeps what the user saved on the building form (ticket 001) and the bill form
(ticket 002) in the browser session, so both are available together for the assessment later.

## Interface

No new fields or pages. Both forms look the same as before.

## Rules

- Values are stored only when a form is saved successfully. A form with errors stores nothing and
  keeps the previously saved values.
- An unknown postal code blocks saving, so it stores nothing either. If Zippopotam is unavailable,
  the form still saves (ticket 003 behaviour), so its values are stored.
- The values are stored as the user typed them (the same text the form shows), under
  `session["building"]` and `session["bill"]`.
- Saving a form again replaces its stored values.
- Opening a form (GET) fills it in with its stored values, if there are any. A POST with errors
  shows what the user just typed, not the stored values.
- The session is signed with `SECRET_KEY` from the environment. Without it, a fixed development
  key from the code is used. Setting `SECRET_KEY` on Render is a deploy step, not checked by the
  app.

## Prerequisites

Tickets 001 and 002.

## After this step

The benchmark (energy use per m² and efficiency class) can read both forms' values from the
session. It must parse and validate them again with the existing functions, not trust them: a
cookie can be forged when the development key is used, and validation rules may change after a
value was saved. Values that fail count as "not saved yet".

## Error / confirmation behavior

Unchanged from tickets 001 and 002.

## Known limitations

- The data lives in a browser cookie: it is gone when the browser is closed, when cookies are
  cleared, or on another device.
- The town and coordinates from Zippopotam are not stored; a later step that needs them looks
  them up again.
