import os

from flask import Flask, flash, redirect, render_template, request, session, url_for

from services.benchmark import AN_FACTOR, GEG_CLASSES, compute_benchmark
from services.postal_lookup import lookup_postal_code
from validators.bill import ENERGY_CARRIERS, parse_cost, parse_date, validate_utility_bill
from validators.building import (
    HEATING_TYPES,
    WINDOW_LABELS,
    WINDOW_TYPES,
    parse_postal_code,
    validate_building_characteristics,
)

app = Flask(__name__)
# The session cookie is signed with this key. Set SECRET_KEY on Render; the fallback is for local use only.
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-not-secret")



# Numbers and dates on the pages use the German format (1.450,50 €, 31.12.2025), like the bill.
@app.template_filter("de_number")
def de_number(value, decimals=0):
    text = f"{value:,.{decimals}f}"
    return text.replace(",", " ").replace(".", ",").replace(" ", ".")


@app.template_filter("de_date")
def de_date(value):
    return value.strftime("%d.%m.%Y")


@app.context_processor
def window_labels():
    # The stored values stay "1 layer" etc. (ticket 001); the pages show the usual glazing names.
    return {"window_labels": WINDOW_LABELS}


FIELDS = ["postal_code", "area", "building_age", "heating_type", "windows_type"]
BILL_FIELDS = ["energy_carrier", "start_date", "end_date", "consumption_kwh", "total_cost"]


def _to_int(text):
    try:
        return int(text)
    except ValueError:
        return None


def _add_error(result, field, message):
    result["errors"][field] = message
    result["status"] = "error"
    result["message"] = " ".join(result["errors"].values())


def _check_postal_code(result, postal_code):
    # Only ask Zippopotam about codes that pass the local check. An unknown code blocks saving;
    # if Zippopotam is unavailable, the local check is the backup and the form still saves.
    if "postal_code" not in result["errors"]:
        location = lookup_postal_code(postal_code)
        if location["status"] == "not_found":
            _add_error(result, "postal_code", "We couldn't find this postal code. Please check the digits.")
        else:
            result["location"] = location


@app.route("/", methods=["GET", "POST"])
def building_form():
    values = {field: request.form.get(field, "") for field in FIELDS}
    result = None
    if request.method == "POST":
        postal_code = parse_postal_code(values["postal_code"])
        result = validate_building_characteristics(
            postal_code=postal_code,
            area=_to_int(values["area"]),
            building_age=_to_int(values["building_age"]),
            heating_type=values["heating_type"],
            windows_type=values["windows_type"],
        )
        _check_postal_code(result, postal_code)
        if result["status"] == "confirmed":
            session["building"] = values
            # "Next" moves on to the bill; landing there confirms the save. The town found for the
            # postal code travels with the redirect as a one-time message at the top of that page.
            flash(result["location"], "location")
            return redirect(url_for("bill_form"))
    else:
        values = session.get("building", values)
    return render_template(
        "building_form.html",
        values=values,
        result=result,
        heating_types=HEATING_TYPES,
        window_types=WINDOW_TYPES,
    )


@app.route("/bill", methods=["GET", "POST"])
def bill_form():
    values = {field: request.form.get(field, "") for field in BILL_FIELDS}
    result = None
    if request.method == "POST":
        result = validate_utility_bill(
            energy_carrier=values["energy_carrier"],
            start_date=parse_date(values["start_date"]),
            end_date=parse_date(values["end_date"]),
            consumption_kwh=_to_int(values["consumption_kwh"]),
            total_cost=parse_cost(values["total_cost"]),
        )
        if result["status"] == "confirmed":
            session["bill"] = values
            return redirect(url_for("results"))
    else:
        values = session.get("bill", values)
    return render_template(
        "bill_form.html",
        values=values,
        result=result,
        energy_carriers=ENERGY_CARRIERS,
    )


def _saved_building():
    # The session holds the raw form text (ticket 004), so parse and validate it again instead of
    # trusting it. Returns None if it's missing or no longer valid (e.g. saved by an older version).
    values = session.get("building")
    if not values:
        return None
    building = {
        "postal_code": parse_postal_code(values.get("postal_code", "")),
        "area": _to_int(values.get("area", "")),
        "building_age": _to_int(values.get("building_age", "")),
        "heating_type": values.get("heating_type", ""),
        "windows_type": values.get("windows_type", ""),
    }
    if validate_building_characteristics(**building)["status"] != "confirmed":
        return None
    return building


def _saved_bill():
    values = session.get("bill")
    if not values:
        return None
    bill = {
        "energy_carrier": values.get("energy_carrier", ""),
        "start_date": parse_date(values.get("start_date", "")),
        "end_date": parse_date(values.get("end_date", "")),
        "consumption_kwh": _to_int(values.get("consumption_kwh", "")),
        "total_cost": parse_cost(values.get("total_cost", "")),
    }
    if validate_utility_bill(**bill)["status"] != "confirmed":
        return None
    return bill


@app.route("/results")
def results():
    building = _saved_building()
    if building is None:
        flash("Fill in your building first, then your utility bill, to see your results.", "info")
        return redirect(url_for("building_form"))
    bill = _saved_bill()
    if bill is None:
        flash("Add your utility bill to see your results.", "info")
        return redirect(url_for("bill_form"))
    benchmark = compute_benchmark(
        living_area=building["area"],
        heating_type=building["heating_type"],
        energy_carrier=bill["energy_carrier"],
        start_date=bill["start_date"],
        end_date=bill["end_date"],
        consumption_kwh=bill["consumption_kwh"],
        total_cost_eur=float(bill["total_cost"]),
    )
    return render_template(
        "result.html",
        building=building,
        bill=bill,
        benchmark=benchmark,
        geg_classes=GEG_CLASSES,
        an_area=building["area"] * AN_FACTOR,
    )


@app.route("/how-it-works")
def guide():
    building = _saved_building()
    bill = _saved_bill() if building is not None else None
    if building is not None and bill is not None:
        next_url = url_for("results")
        next_label = "View your results"
    elif building is not None:
        next_url = url_for("bill_form")
        next_label = "Continue to your utility bill"
    else:
        next_url = url_for("building_form")
        next_label = "Start with your building"
    return render_template(
        "guide.html",
        geg_classes=GEG_CLASSES,
        next_url=next_url,
        next_label=next_label,
    )


if __name__ == "__main__":
    app.run(debug=True)
