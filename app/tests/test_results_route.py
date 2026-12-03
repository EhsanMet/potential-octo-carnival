import pytest

from app import app

# 100 m² living area heated with gas; a full year's gas bill of 15,000 kWh for 1,800 €.
# Expected: 15,000 / (1.2 × 100) = 125 kWh/m² A_N → class D; 150 kWh/m² living area vs the
# Heizspiegel gas average of 120 → 25 % above; 12.0 ct per kWh; 150 € per month.
BUILDING = {
    "postal_code": "10115",
    "area": "100",
    "building_age": "40",
    "heating_type": "Gas",
    "windows_type": "2 layers",
}
BILL = {
    "energy_carrier": "Gas",
    "start_date": "2025-01-01",
    "end_date": "2025-12-31",
    "consumption_kwh": "15000",
    "total_cost": "1800,00",
}


def get_results(building=BUILDING, bill=BILL):
    client = app.test_client()
    with client.session_transaction() as session:
        if building is not None:
            session["building"] = building
        if bill is not None:
            session["bill"] = bill
    return client.get("/results")


def test_comparable_home_shows_class_comparison_and_costs():
    response = get_results()
    page = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "125 kWh per m² per year" in page
    assert "class D" in page
    assert 'class="c-5 current"' in page
    assert "25 % above the average" in page
    assert "average for gas heating is 120 kWh" in page
    assert "15.000 kWh" in page
    assert "1.800,00 €" in page
    assert "150,00 €" in page
    assert "12,0 ct" in page
    assert "Not comparable" not in page
    assert "Short billing period" not in page
    assert "Heizstromzähler" not in page


def test_summary_shows_all_saved_inputs():
    page = get_results().get_data(as_text=True)
    for text in ["10115", "100 m²", "40 years", "Gas", "Double glazing", "01.01.2025", "31.12.2025", "1.800,00 €"]:
        assert text in page


def test_below_average_home():
    page = get_results(bill={**BILL, "consumption_kwh": "10800"}).get_data(as_text=True)
    assert "10 % below the average" in page


def test_mismatched_bill_is_not_comparable_but_still_shows_costs():
    page = get_results(bill={**BILL, "energy_carrier": "Electricity"}).get_data(as_text=True)
    assert "Not comparable." in page
    assert " current\">" not in page
    assert "class D" not in page
    assert "above the average" not in page
    assert "15.000 kWh" in page
    assert "12,0 ct" in page


def test_other_heating_type_is_not_comparable():
    page = get_results(
        building={**BUILDING, "heating_type": "Other"}, bill={**BILL, "energy_carrier": "Other"}
    ).get_data(as_text=True)
    assert "Not comparable." in page


def test_short_period_shows_warning_but_still_shows_result():
    # 2025-01-01 to 2025-07-31 is 212 days: allowed by the bill form, but under 11 months.
    page = get_results(bill={**BILL, "end_date": "2025-07-31"}).get_data(as_text=True)
    assert "Short billing period" in page
    assert "212 days" in page
    assert " current\">" in page


def test_electric_heating_shows_meter_note_and_no_average():
    page = get_results(
        building={**BUILDING, "heating_type": "Electric"}, bill={**BILL, "energy_carrier": "Electricity"}
    ).get_data(as_text=True)
    assert "Heizstromzähler" in page
    assert "class D" in page
    assert "nothing to compare with" in page


def test_heat_pump_is_compared_with_its_own_average():
    page = get_results(
        building={**BUILDING, "heating_type": "Heat pump"},
        bill={**BILL, "energy_carrier": "Electricity", "consumption_kwh": "3100"},
    ).get_data(as_text=True)
    assert "average for heat pump heating is 31 kWh" in page
    assert "about the same as the average" in page
    assert "Heizstromzähler" in page


def test_disclaimer_and_advice_links():
    page = get_results().get_data(as_text=True)
    assert "not an official energy certificate" in page
    assert "no weather or climate adjustment" in page
    assert "https://www.verbraucherzentrale.de/wissen/energie/energetische-sanierung" in page
    assert "https://www.energie-effizienz-experten.de/" in page


@pytest.mark.parametrize(
    "building, bill, expected_location",
    [
        (None, None, "/"),
        (None, BILL, "/"),
        (BUILDING, None, "/bill"),
    ],
)
def test_missing_form_redirects_to_it(building, bill, expected_location):
    response = get_results(building=building, bill=bill)
    assert response.status_code == 302
    assert response.headers["Location"] == expected_location


def test_session_from_older_version_redirects_to_building_form():
    # Before the postal_code rename, the session stored the key "zip_code".
    old = {**BUILDING, "zip_code": BUILDING["postal_code"]}
    del old["postal_code"]
    response = get_results(building=old)
    assert response.headers["Location"] == "/"


def test_invalid_saved_bill_redirects_to_bill_form():
    response = get_results(bill={**BILL, "consumption_kwh": "abc"})
    assert response.headers["Location"] == "/bill"


def _lede(page):
    start = page.index('<p class="lede">')
    return " ".join(page[start:page.index("</p>", start)].split())


# The answer comes first, in one sentence, before the caveats and the detail.
def test_summary_line_leads_with_class_comparison_and_monthly_cost():
    lede = _lede(get_results().get_data(as_text=True))
    assert "Energy class <strong>D</strong>, <strong>25 % above the average</strong> for gas heating." in lede
    assert "about <strong>150&nbsp;€ a month</strong>" in lede


def test_summary_line_of_a_mismatched_bill_only_gives_the_cost():
    lede = _lede(get_results(bill={**BILL, "energy_carrier": "Electricity"}).get_data(as_text=True))
    assert "Energy class" not in lede
    assert "€ a month" in lede


def test_german_terms_are_marked_as_german():
    page = get_results().get_data(as_text=True)
    assert '<em lang="de">Energieausweis</em>' in page


def test_inputs_link_back_to_both_forms():
    page = get_results().get_data(as_text=True)
    assert 'go back to <a href="/">Building</a>' in page
    assert '<a href="/bill">Utility bill</a>' in page


@pytest.mark.parametrize(
    "building, message",
    [
        (None, "Fill in your building first, then your utility bill, to see your results."),
        (BUILDING, "Add your utility bill to see your results."),
    ],
)
def test_missing_form_redirect_says_why(building, message):
    client = app.test_client()
    with client.session_transaction() as session:
        if building is not None:
            session["building"] = building
    response = client.get("/results", follow_redirects=True)
    assert message in response.get_data(as_text=True)


def test_nav_has_results_link():
    response = app.test_client().get("/")
    assert b'href="/results"' in response.data
