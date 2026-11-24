import os

from flask import Flask, render_template, request, session

from services.postal_lookup import lookup_postal_code
from validators.bill import ENERGY_CARRIERS, parse_cost, parse_date, validate_utility_bill
from validators.building import (
    HEATING_TYPES,
    WINDOW_TYPES,
    parse_postal_code,
    validate_building_characteristics,
)

app = Flask(__name__)
# The session cookie is signed with this key. Set SECRET_KEY on Render; the fallback is for local use only.
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-not-secret")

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
            _add_error(result, "postal_code", "This postal code doesn't exist. Please check it.")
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
    else:
        values = session.get("bill", values)
    return render_template(
        "bill_form.html",
        values=values,
        result=result,
        energy_carriers=ENERGY_CARRIERS,
    )


if __name__ == "__main__":
    app.run(debug=True)
