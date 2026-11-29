# Energy Audit Platform

A web app for people in Germany that collects their building's details and their energy bill, as
the first step towards showing which improvement would lower that bill most.

**Try it online, no installation needed:** https://potential-octo-carnival.onrender.com/

Open the link in your browser and fill in the forms. It runs on Render's free plan, so the first
visit after a quiet period can take up to a minute to load. To run it on your own computer instead,
see [How to run it](#how-to-run-it).

![The building form after saving postal code 81673: the app shows München, Bayern and its coordinates](docs/Screenshot.png)

_For the Coding with AI course_

## What this is

"My bill is expensive and the options are too complex to compare."

This is a web app for people in Germany who want to lower their energy bill but don't know which
improvement would help most. It asks for two things:

- **The building** (`/`): postal code, living area in m², building age, heating type and windows
  type. The postal code is checked with [Zippopotam.us](https://docs.zippopotam.us/docs/v1/), and
  the page shows the town, state and coordinates.
- **The utility bill** (`/bill`): energy carrier, billing period, consumption in kWh and total cost.

Both forms remember what you saved, so the next step can use them together. That next step,
suggesting improvements, is not built yet (see [What it does not do yet](#what-it-does-not-do-yet)).

## Before you start

- **Python 3.13.** The app was tested with Python 3.13.1 on Windows 11.
- **git**, to clone the repository.
- **An internet connection** for the postal-code check. Without it, the app still works: it falls
  back to checking the format of the code and saves with a note.
- **No accounts or API keys** are needed to run it on your computer. Zippopotam.us needs no key.
- **`SECRET_KEY`** (an environment variable) signs the session cookie that remembers your form
  values. You can leave it out locally, and the app then uses a development key from the code.
  On a real deployment (this one runs on Render), you **must** set it to a long random value.

`requirements.txt` doesn't pin versions. The last tested set was Flask 3.1.3, gunicorn 27.0.1 and
pytest 9.2.0.

## How to run it

These commands are for Windows PowerShell. They were copied from a fresh clone, along with the
lines they print.

```
git clone https://github.com/EhsanMet/potential-octo-carnival.git
cd potential-octo-carnival
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd app
python -m pytest
python app.py
```

On macOS or Linux, use `python3 -m venv .venv` and `source .venv/bin/activate` instead.

Stop the app with `Ctrl+C`.

## How to know it worked

**The tests:** `python -m pytest` ends with this line (the time will differ):

```
============================= 159 passed in 0.78s =============================
```

**The app:** `python app.py` prints:

```
 * Serving Flask app 'app'
 * Debug mode: on
WARNING: This is a development server. Do not use it in a production deployment. Use a production WSGI server instead.
 * Running on http://127.0.0.1:5000
Press CTRL+C to quit
```

Then open http://127.0.0.1:5000 in your browser:

1. You see the **Building characteristics** form. Enter postal code `10115`, area `120`, age
   `40`, heating `Gas`, windows `2 layers` and press Save. A green box says **"Building
   characteristics saved."** Below it you see **📍 10115 Berlin, Berlin** and the coordinates
   **52.532, 13.3922**.
2. Try postal code `12000`. It has the right format but doesn't exist, so you get **"This postal
   code doesn't exist. Please check it."** and nothing is saved. A code outside the German range,
   like `99999`, gives **"Postal code must be a valid German postal code."** instead.
3. Click **Utility bill** in the menu at the top. Enter `Gas`, from `2025-01-01` to `2025-12-31`,
   `15000` kWh, cost `1800,00`, and press Save. You see **"Utility bill saved."**
4. Click **Building** in the menu. The form is still filled in with the values you saved in step 1.

## What it does not do yet

- **No suggestions.** There's no results page, no energy-use calculation and no improvement
  suggestions yet. That's the main point of the MVP, and it's the next piece of work.
- **The heating types aren't matched to suggestions yet.** The list (Gas, Oil, District heating,
  Heat pump, Electric, Wood/pellets, Other) was chosen before the suggestion logic exists, so it
  may change.
- **Data only lives in your browser.** The saved values are kept in a session cookie, not in a
  database. They're gone when you close the browser, clear cookies or switch device.
- **Germany only.** Postal codes and the Zippopotam lookup are for Germany.
- **Some number formats are handled wrongly.** The cost field accepts `1e3` and `1_000` as
  1000 €, and rejects the German format `1.234,56`.
- **A bill that ends today can be rejected late at night.** The live server uses UTC time, so
  between midnight and 1–2 a.m. German time, "today" is still yesterday there.
- **Errors only appear after you press Save.** The forms are checked on the server, not while you
  type (see the ADR below for why).
- **The town and coordinates aren't saved.** They're only shown after saving the building form.

## How I used AI

I'm not a programmer; my background is energy. Most of the code in this project was written by an
AI coding assistant (Claude Code), not by me. My part was the problem, the decisions and the
specs, and checking and approving every change before it was kept.

- **Planning.** It turned my idea into small tickets and suggested fields and rules. I chose the
  final ones myself, for example building age instead of year built, and server-rendered forms
  instead of live JavaScript checks (see ADR 0001).
- **Code and tests.** It wrote the Flask code and the tests from my specs. Before approving a
  change, I ran the tests and tried the form in the browser.
- **Where I overrode it.** For the postal code bug, I removed the assistant's debugging work and
  did the steps myself with the course worksheet, then kept the fix and its regression test.
- **Where it didn't help.** It gave building-physics numbers (heat-loss values, energy class
  limits) without sources. None of them are in the app. I asked Gemini to check them against
  official sources.
- **Code review.** An AI review listed 17 possible issues. I chose to fix one (one name for the
  postal code; the same 159 tests passed before and after) and kept the rest as open work.
- **This README.** I wrote it together with the assistant, and I ran every setup command myself
  from a fresh clone to check that it works.

## Where the decisions live

- **Architecture decisions (ADRs):**
  - [ADR 0001 — Server-rendered Flask forms, validated on the server](docs/adr/0001-server-rendered-flask-forms.md)
- **Tickets and specs** (what each step had to do, and its exact rules):
  - 001 — Building characteristics form: [ticket](docs/tickets/001-building-characteristics-form/ticket.md) · [spec](docs/tickets/001-building-characteristics-form/spec.md)
  - 002 — Utility bill entry form: [ticket](docs/tickets/002-utility-bill-entry/ticket.md) · [spec](docs/tickets/002-utility-bill-entry/spec.md)
  - 004 — Link the forms via the session: [ticket](docs/tickets/004-link-forms-session/ticket.md) · [spec](docs/tickets/004-link-forms-session/spec.md)
  - 003 — The postal-code lookup was built without a ticket file. Its rules are in the commit
    history and in `app/services/postal_lookup.py`.
