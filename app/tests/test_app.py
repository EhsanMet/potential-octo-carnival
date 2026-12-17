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


# "Next" saves and moves on: landing on the next page is the confirmation, so there's no
# separate "saved" banner.
def test_valid_submit_moves_on_without_saved_banner():
    response = app.test_client().post("/", data=VALID_FORM, follow_redirects=True)
    assert response.request.path == "/bill"
    assert b"Building characteristics saved." not in response.data


def test_valid_building_redirects_to_bill():
    response = app.test_client().post("/", data=VALID_FORM)
    assert response.status_code == 302
    assert response.headers["Location"] == "/bill"


def test_location_is_shown_only_once():
    client = app.test_client()
    client.post("/", data=VALID_FORM, follow_redirects=True)
    assert b"Berlin, Berlin" not in client.get("/bill").data


def test_buttons_name_the_next_step():
    assert b'<button type="submit">Next</button>' in app.test_client().get("/").data
    assert b'<button type="submit">See results</button>' in app.test_client().get("/bill").data


def test_non_number_area_shows_error():
    response = app.test_client().post("/", data={**VALID_FORM, "area": "abc"})
    assert b"Living area must be a whole number" in response.data


VALID_BILL = {
    "energy_carrier": "Gas",
    "start_date": "2025-01-01",
    "end_date": "2025-12-31",
    "consumption_kwh": "12000",
    "total_cost": "1234,56",
}


def test_valid_bill_opens_results_without_saved_banner():
    client = app.test_client()
    client.post("/", data=VALID_FORM)
    response = client.post("/bill", data=VALID_BILL, follow_redirects=True)
    assert response.request.path == "/results"
    assert b"Utility bill saved." not in response.data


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
    assert "52.532" not in page  # coordinates mean nothing to a homeowner


def test_field_errors_are_linked_for_screen_readers():
    response = app.test_client().post("/", data={**VALID_FORM, "area": "abc"})
    page = response.get_data(as_text=True)
    assert 'id="area" name="area" type="number" aria-invalid="true" aria-describedby="area-error"' in page
    assert '<p class="error" id="area-error">' in page
    assert 'aria-describedby="postal_code-error"' not in page


# Before the first Next, a field shows its hint; after a failed Next, the error replaces it.
def test_hint_is_shown_until_the_field_has_an_error():
    page = app.test_client().get("/").get_data(as_text=True)
    assert 'aria-describedby="area-hint"' in page
    assert '<p class="hint" id="area-hint">Whole number, e.g. 85</p>' in page
    page = app.test_client().post("/", data={**VALID_FORM, "area": "abc"}).get_data(as_text=True)
    assert 'id="area-hint"' not in page


def test_first_field_with_an_error_gets_focus():
    response = app.test_client().post("/", data={**VALID_FORM, "area": "abc", "heating_type": ""})
    page = response.get_data(as_text=True)
    assert page.count(" autofocus") == 1
    assert 'aria-describedby="area-error" autofocus' in page


def test_billing_dates_share_one_error_and_the_start_date_gets_focus():
    response = app.test_client().post("/bill", data={**VALID_BILL, "end_date": "2025-03-31"})
    page = response.get_data(as_text=True)
    assert page.count('aria-describedby="billing_period-error"') == 2
    assert page.count('id="billing_period-error"') == 1
    assert ('id="start_date" name="start_date" type="date" aria-invalid="true" '
            'aria-describedby="billing_period-error" autofocus') in page


def test_no_autofocus_before_the_first_next():
    assert b"autofocus" not in app.test_client().get("/").data
    assert b"autofocus" not in app.test_client().get("/bill").data


def test_windows_show_glazing_names_but_keep_stored_values():
    page = app.test_client().get("/").get_data(as_text=True)
    assert '<option value="1 layer">Single glazing</option>' in page
    assert '<option value="3 layers">Triple glazing</option>' in page


def test_unknown_postal_code_shows_error_and_does_not_save(monkeypatch):
    import app as app_module

    monkeypatch.setattr(app_module, "lookup_postal_code", lambda postal_code: {"status": "not_found"})
    response = app.test_client().post("/", data=VALID_FORM)
    assert b"Building characteristics saved." not in response.data
    assert "We couldn't find this postal code." in html.unescape(response.get_data(as_text=True))


# When Zippopotam is unavailable, the local check is the backup: the form still saves.
def test_lookup_unavailable_saves_with_backup_note(monkeypatch):
    import app as app_module

    monkeypatch.setattr(app_module, "lookup_postal_code", lambda postal_code: {"status": "unavailable"})
    response = app.test_client().post("/", data=VALID_FORM, follow_redirects=True)
    assert response.request.path == "/bill"
    assert "couldn't verify this postal code right now" in response.get_data(as_text=True)


def test_locally_invalid_postal_code_does_not_call_lookup(monkeypatch):
    import app as app_module

    calls = []
    monkeypatch.setattr(app_module, "lookup_postal_code", lambda postal_code: calls.append(postal_code))
    response = app.test_client().post("/", data={**VALID_FORM, "postal_code": "999999"})
    assert calls == []
    assert b"Enter a German postal code with 5 digits, e.g. 10115." in response.data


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
    assert b"Enter a German postal code with 5 digits, e.g. 10115." in response.data
    assert b"Building characteristics saved." not in response.data


def test_unknown_postal_code_error_shows_together_with_other_errors(monkeypatch):
    import app as app_module

    monkeypatch.setattr(app_module, "lookup_postal_code", lambda postal_code: {"status": "not_found"})
    response = app.test_client().post("/", data={**VALID_FORM, "area": "abc"})
    page = html.unescape(response.get_data(as_text=True))
    assert "We couldn't find this postal code." in page
    assert "Living area must be a whole number" in page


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
    assert b'<option value="2 layers" selected>Double glazing</option>' in response.data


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


@pytest.mark.parametrize(
    "value, decimals, expected",
    [(1450.5, 2, "1.450,50"), (12000, 0, "12.000"), (12.06, 1, "12,1"), (999, 0, "999"),
     (1234567.891, 2, "1.234.567,89")],
)
def test_numbers_use_the_german_format(value, decimals, expected):
    from app import de_number

    assert de_number(value, decimals) == expected


def test_building_page_explains_steps_and_links_to_guide():
    page = app.test_client().get("/").get_data(as_text=True)
    assert "no account and nothing uploaded" in page
    assert "GEG energy class" in page
    assert "German average" in page
    assert "monthly cost" in page
    assert "stays in your browser" in page
    assert 'href="/how-it-works"' in page


def test_all_pages_link_to_guide():
    client = app.test_client()
    for path in ["/", "/bill", "/how-it-works"]:
        page = client.get(path).get_data(as_text=True)
        assert 'href="/how-it-works"' in page
    guide_page = client.get("/how-it-works").get_data(as_text=True)
    assert 'href="/how-it-works" aria-current="page"' in guide_page


def test_guide_page_explains_inputs_outputs_and_limits():
    response = app.test_client().get("/how-it-works")
    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "What to have ready" in page
    for label in ["A+", "A", "B", "C", "D", "E", "F", "G", "H"]:
        assert f">{label}<" in page
    assert "Heizspiegel" in page
    assert "150,00 €" in page
    assert "Stays in your browser only" in page
    assert '<em lang="de">Energieausweis</em>' in page


def test_guide_cta_follows_user_progress():
    client = app.test_client()
    empty_page = client.get("/how-it-works").get_data(as_text=True)
    assert 'class="button" href="/">Start with your building</a>' in empty_page

    with client.session_transaction() as session:
        session["building"] = VALID_FORM
    building_only_page = client.get("/how-it-works").get_data(as_text=True)
    assert 'class="button" href="/bill">Continue to your utility bill</a>' in building_only_page

    with client.session_transaction() as session:
        session["bill"] = VALID_BILL
    ready_page = client.get("/how-it-works").get_data(as_text=True)
    assert 'class="button" href="/results">View your results</a>' in ready_page
