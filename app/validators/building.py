import re

from validators.common import is_integer

GERMANY_POSTAL_CODE_MIN = 1067
GERMANY_POSTAL_CODE_MAX = 99998

AREA_MAX = 500
BUILDING_AGE_MAX = 300

HEATING_TYPES = ["Gas", "Oil", "District heating", "Heat pump", "Electric", "Wood/pellets", "Other"]
WINDOW_TYPES = ["1 layer", "2 layers", "3 layers"]
# What the form and results show for each stored value.
WINDOW_LABELS = {"1 layer": "Single glazing", "2 layers": "Double glazing", "3 layers": "Triple glazing"}


def parse_postal_code(text):
    # A German postal code is exactly 5 digits; int() alone would also accept "1067", "10_115" or "+10115".
    text = text.strip()
    return int(text) if re.fullmatch(r"[0-9]{5}", text) else None


def validate_postal_code(postal_code):
    return is_integer(postal_code) and GERMANY_POSTAL_CODE_MIN <= postal_code <= GERMANY_POSTAL_CODE_MAX


def validate_area(area):
    return is_integer(area) and 0 < area < AREA_MAX


def validate_building_age(building_age):
    return is_integer(building_age) and 0 <= building_age < BUILDING_AGE_MAX


def validate_heating_type(heating_type):
    return heating_type in HEATING_TYPES


def validate_windows_type(windows_type):
    return windows_type in WINDOW_TYPES


def validate_building_characteristics(postal_code, area, building_age, heating_type, windows_type):
    errors = {}
    if not validate_postal_code(postal_code):
        errors["postal_code"] = "Enter a German postal code with 5 digits, e.g. 10115."
    if not validate_area(area):
        errors["area"] = "Living area must be a whole number from 1 to 499 m²."
    if not validate_building_age(building_age):
        errors["building_age"] = "Building age must be a whole number from 0 to 299."
    if not validate_heating_type(heating_type):
        errors["heating_type"] = "Please choose a heating type."
    if not validate_windows_type(windows_type):
        errors["windows_type"] = "Please choose a windows type."

    if errors:
        return {"status": "error", "message": " ".join(errors.values()), "errors": errors}
    return {"status": "confirmed", "message": "Building characteristics saved.", "errors": {}}
