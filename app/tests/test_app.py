import html

import pytest

from app import app

VALID_FORM = {
    "postal_code": "01067",
    "area": "120",
    "building_age": "50",
    "heating_type": "Gas",
    "windows_type": "2 layers",
}


# "Next" saves and moves on: the confirmation appears at the top of the next page.
def test_valid_submit_shows_confirmation():
    response = app.test_client().post("/", data=VALID_FORM, follow_redirects=True)
    assert response.request.path == "/bill"
    assert b"Building characteristics saved." in response.data


def test_valid_building_redirects_to_bill():
    response = app.test_client().post("/", data=VALID_FORM)
    assert response.status_code == 302
    assert response.headers["Location"] == "/bill"


def test_confirmation_is_shown_only_once():
    client = app.test_client()
    client.post("/", data=VALID_FORM, follow_redirects=True)
    assert b"Building characteristics saved." not in client.get("/bill").data


def test_buttons_say_next():
    for page in ["/", "/bill"]:
        data = app.test_client().get(page).data
        assert b'<button type="submit">Next</button>' in data
        assert b">Save<" not in data


def test_non_number_area_shows_error():
    response = app.test_client().post("/", data={**VALID_FORM, "area": "abc"})
    assert b"Area must be a whole number" in response.data


VALID_BILL = {
    "energy_carrier": "Gas",
    "start_date": "2025-01-01",
    "end_date": "2025-12-31",
    "consumption_kwh": "12000",
    "total_cost": "1234,56",
}


def test_valid_bill_shows_confirmation():
    client = app.test_client()
    client.post("/", data=VALID_FORM)
    response = client.post("/bill", data=VALID_BILL, follow_redirects=True)
    assert response.request.path == "/results"
    assert b"Utility bill saved." in response.data


def test_valid_bill_redirects_to_results():
    response = app.test_client().post("/bill", data=VALID_BILL)
    assert response.status_code == 302
    assert response.headers["Location"] == "/results"


def test_invalid_bill_stays_on_bill_page():
    response = app.test_client().post("/bill", data={**VALID_BILL, "consumption_kwh": "abc"})
    assert response.status_code == 200
    assert b"Consumption must be a whole number" in response.data


def test_short_billing_period_shows_error():
    response = app.test_client().post("/bill", data={**VALID_BILL, "end_date": "2025-03-31"})
    assert b"Billing period must be 6 months to 3 years" in response.data


def test_cost_with_three_decimals_shows_error():
    response = app.test_client().post("/bill", data={**VALID_BILL, "total_cost": "12,345"})
    assert b"Total cost must be more than 0" in response.data


def test_nav_links_both_pages():
    response = app.test_client().get("/bill")
    assert b'href="/"' in response.data
    assert b'href="/bill"' in response.data


def test_valid_submit_shows_location():
    response = app.test_client().post("/", data=VALID_FORM, follow_redirects=True)
    page = response.get_data(as_text=True)
    assert "10115 Berlin, Berlin" in page
    assert '<svg class="icon"' in page  # a drawn map-pin icon, not an emoji
    assert b"52.532, 13.3922" in response.data


def test_field_errors_are_linked_for_screen_readers():
    response = app.test_client().post("/", data={**VALID_FORM, "area": "abc"})
    page = response.get_data(as_text=True)
    assert 'id="area" name="area" aria-invalid="true" aria-describedby="area-error"' in page
    assert '<p class="error" id="area-error">' in page
    assert 'aria-describedby="postal_code-error"' not in page


def test_unknown_postal_code_shows_error_and_does_not_save(monkeypatch):
    import app as app_module

    monkeypatch.setattr(app_module, "lookup_postal_code", lambda postal_code: {"status": "not_found"})
    response = app.test_client().post("/", data=VALID_FORM)
    assert b"Building characteristics saved." not in response.data
    assert "This postal code doesn't exist." in html.unescape(response.get_data(as_text=True))


# When Zippopotam is unavailable, the local check is the backup: the form still saves.
def test_lookup_unavailable_saves_with_backup_note(monkeypatch):
    import app as app_module

    monkeypatch.setattr(app_module, "lookup_postal_code", lambda postal_code: {"status": "unavailable"})
    response = app.test_client().post("/", data=VALID_FORM, follow_redirects=True)
    assert b"Building characteristics saved." in response.data
    assert "couldn't verify this postal code right now" in response.get_data(as_text=True)


def test_locally_invalid_postal_code_does_not_call_lookup(monkeypatch):
    import app as app_module

    calls = []
    monkeypatch.setattr(app_module, "lookup_postal_code", lambda postal_code: calls.append(postal_code))
    response = app.test_client().post("/", data={**VALID_FORM, "postal_code": "999999"})
    assert calls == []
    assert b"Postal code must be a valid German postal code." in response.data


# A German postal code is exactly 5 digits. Other input must not be turned into a number that
# happens to be a real code (e.g. "1067" -> 01067 Dresden).
@pytest.mark.parametrize("postal_code", ["1067", "001067", "10_115", "+10115", "١٠١١٥"])
def test_postal_code_that_is_not_five_digits_shows_error(monkeypatch, postal_code):
    import app as app_module

    calls = []

    def lookup(postal_code):
        calls.append(postal_code)
        return {"status": "unavailable"}

    monkeypatch.setattr(app_module, "lookup_postal_code", lookup)
    response = app.test_client().post("/", data={**VALID_FORM, "postal_code": postal_code})
    assert calls == []
    assert b"Postal code must be a valid German postal code." in response.data
    assert b"Building characteristics saved." not in response.data


def test_unknown_postal_code_error_shows_together_with_other_errors(monkeypatch):
    import app as app_module

    monkeypatch.setattr(app_module, "lookup_postal_code", lambda postal_code: {"status": "not_found"})
    response = app.test_client().post("/", data={**VALID_FORM, "area": "abc"})
    page = html.unescape(response.get_data(as_text=True))
    assert "This postal code doesn't exist." in page
    assert "Area must be a whole number" in page


# Ticket 004: a successful save keeps the form's values in the session, so the assessment can use
# the building and the bill together.
def test_valid_building_is_stored_in_session():
    client = app.test_client()
    client.post("/", data=VALID_FORM)
    with client.session_transaction() as session:
        assert session["building"] == VALID_FORM


def test_invalid_building_is_not_stored_in_session():
    client = app.test_client()
    client.post("/", data={**VALID_FORM, "area": "abc"})
    with client.session_transaction() as session:
        assert "building" not in session


def test_unknown_postal_code_is_not_stored_in_session(monkeypatch):
    import app as app_module

    monkeypatch.setattr(app_module, "lookup_postal_code", lambda postal_code: {"status": "not_found"})
    client = app.test_client()
    client.post("/", data=VALID_FORM)
    with client.session_transaction() as session:
        assert "building" not in session


def test_invalid_building_keeps_previously_saved_values():
    client = app.test_client()
    client.post("/", data=VALID_FORM)
    client.post("/", data={**VALID_FORM, "area": "abc"})
    with client.session_transaction() as session:
        assert session["building"] == VALID_FORM


def test_saving_building_again_replaces_stored_values():
    client = app.test_client()
    client.post("/", data=VALID_FORM)
    client.post("/", data={**VALID_FORM, "area": "80"})
    with client.session_transaction() as session:
        assert session["building"]["area"] == "80"


def test_building_is_stored_when_lookup_unavailable(monkeypatch):
    import app as app_module

    monkeypatch.setattr(app_module, "lookup_postal_code", lambda postal_code: {"status": "unavailable"})
    client = app.test_client()
    client.post("/", data=VALID_FORM)
    with client.session_transaction() as session:
        assert session["building"] == VALID_FORM


def test_post_with_errors_shows_typed_values_not_stored_ones():
    client = app.test_client()
    client.post("/", data=VALID_FORM)
    response = client.post("/", data={**VALID_FORM, "area": "abc"})
    assert b'value="abc"' in response.data
    assert b'value="120"' not in response.data


def test_building_form_is_filled_from_session():
    client = app.test_client()
    with client.session_transaction() as session:
        session["building"] = {**VALID_FORM, "area": "87"}
    response = client.get("/")
    assert b'value="87"' in response.data
    assert b"<option selected>2 layers</option>" in response.data


def test_valid_bill_is_stored_in_session():
    client = app.test_client()
    client.post("/bill", data=VALID_BILL)
    with client.session_transaction() as session:
        assert session["bill"] == VALID_BILL


def test_invalid_bill_is_not_stored_in_session():
    client = app.test_client()
    client.post("/bill", data={**VALID_BILL, "end_date": "2025-03-31"})
    with client.session_transaction() as session:
        assert "bill" not in session


def test_bill_form_is_filled_from_session():
    client = app.test_client()
    with client.session_transaction() as session:
        session["bill"] = {**VALID_BILL, "consumption_kwh": "9876"}
    response = client.get("/bill")
    assert b'value="9876"' in response.data


def test_building_and_bill_are_stored_together():
    client = app.test_client()
    client.post("/", data=VALID_FORM)
    client.post("/bill", data=VALID_BILL)
    with client.session_transaction() as session:
        assert session["building"] == VALID_FORM
        assert session["bill"] == VALID_BILL
