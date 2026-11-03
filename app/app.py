import re

from flask import Flask, render_template, request

from services.postal_lookup import lookup_postal_code
from validators.bill import ENERGY_CARRIERS, parse_cost, parse_date, validate_utility_bill
from validators.building import HEATING_TYPES, WINDOW_TYPES, validate_building_characteristics

app = Flask(__name__)

FIELDS = ["zip_code", "area", "building_age", "heating_type", "windows_type"]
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


@app.route("/", methods=["GET", "POST"])
def building_form():
    values = {field: request.form.get(field, "") for field in FIELDS}
    result = None
    if request.method == "POST":
        # A postal code is exactly 5 digits; int() alone would also accept "1067", "10_115" or "+10115".
        zip_text = values["zip_code"].strip()
        zip_code = int(zip_text) if re.fullmatch(r"[0-9]{5}", zip_text) else None
        result = validate_building_characteristics(
            zip_code=zip_code,
            area=_to_int(values["area"]),
            building_age=_to_int(values["building_age"]),
            heating_type=values["heating_type"],
            windows_type=values["windows_type"],
        )
        # Only ask Zippopotam about codes that pass the local check. An unknown code blocks saving;
        # if Zippopotam is unavailable, the local check is the backup and the form still saves.
        if "zip_code" not in result["errors"]:
            location = lookup_postal_code(zip_code)
            if location["status"] == "not_found":
                _add_error(result, "zip_code", "This postal code doesn't exist. Please check it.")
            else:
                result["location"] = location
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
    return render_template(
        "bill_form.html",
        values=values,
        result=result,
        energy_carriers=ENERGY_CARRIERS,
    )


if __name__ == "__main__":
    app.run(debug=True)
