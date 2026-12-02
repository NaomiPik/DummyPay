from playwright.sync_api import expect
from utilities.backend.payment_cards_api import add_payment_card, delete_payment_card, get_payment_card, send_payment_card_validation_request
import pytest



def test_payment_cards_heading(logged_in):
    dashboard_page=logged_in
    payment_cards = dashboard_page.go_to_payment_cards()

    # test for the headings
    expect(payment_cards.main_heading).to_be_visible()
    expect(payment_cards.page_subtitle).to_be_visible()
    expect(payment_cards.add_card_button).to_be_visible()
    expect(payment_cards.info_alert).to_be_visible()
    # expect(payment_cards.empty_title).to_be_visible()
    # expect(payment_cards.empty_description).to_be_visible()


def test_add_payment_card_heading(logged_in):


    dashboard_page=logged_in
    payment_cards = dashboard_page.go_to_payment_cards()
    payment_cards.click_add_card()
    expect(payment_cards.dialog).to_be_visible()
    expect(payment_cards.dialog_heading).to_be_visible()
    expect(payment_cards.cardholder_name).to_be_visible()
    expect(payment_cards.cardholder_name).to_be_editable()
    expect(payment_cards.card_number).to_be_visible()
    expect(payment_cards.card_number).to_be_editable()
    expect(payment_cards.expiry).to_be_visible()
    expect(payment_cards.expiry).to_be_editable()
    expect(payment_cards.cvv).to_be_visible()
    expect(payment_cards.cvv).to_be_editable()
    expect(payment_cards.button_cancel).to_be_visible()
    expect(payment_cards.button_add_card_dialog).to_be_visible()
    expect(payment_cards.button_close).to_be_visible()










def test_cancel_delete_payment_card_ui(logged_in):
    card = add_payment_card(
        cardholder_name="Naomi Pik",
        card_number="4242424242424242",
        expiry="11/29",
        cvv="353"
    )


    try:
        dashboard_page = logged_in
        payment_cards = dashboard_page.go_to_payment_cards()


        card_container = payment_cards.get_card_container(
            card["last_four_digits"],
            "Naomi Pik"
        )


        expect(card_container).to_be_visible()


        remove_button = payment_cards.page.get_by_role(
            "button",
            name=f"Remove card ending in {card['last_four_digits']}"
        )


        expect(remove_button).to_be_visible()
        remove_button.click()


        cancel_button = payment_cards.page.get_by_role(
            "button",
            name="Cancel",
            exact=True
        )


        expect(cancel_button).to_be_visible()
        cancel_button.click()


        # Verify that the card still exists
        expect(card_container).to_be_visible()


    finally:
       remaining_card = get_payment_card(card["id"])   
       if remaining_card:
           delete_payment_card(card["id"])


def test_delete_payment_card_ui(logged_in):
    card = add_payment_card(
        cardholder_name="Naomi Pik",
        card_number="4242424242424242",
        expiry="11/29",
        cvv="353"
    )


    try:
        dashboard_page = logged_in
        payment_cards = dashboard_page.go_to_payment_cards()


        card_container = payment_cards.get_card_container(
            card["last_four_digits"],
            "Naomi Pik"
        )


        expect(card_container).to_be_visible()


        remove_button = payment_cards.page.get_by_role(
        "button",
        name=f"Remove card ending in {card['last_four_digits']}"
        )


        
        expect(remove_button).to_be_visible()
        remove_button.click()




        confirm_remove_button = payment_cards.page.get_by_role(
            "button",
            name="Remove",
            exact=True
        )


        expect(confirm_remove_button).to_be_visible()
        confirm_remove_button.click()
        expect(card_container).to_have_count(0)


    finally:
        remaining_card = get_payment_card(card["id"])
    
        if remaining_card:
            delete_payment_card(card["id"])








def test_cancel_add_card_dialog(logged_in):
    dashboard_page = logged_in
    payment_cards = dashboard_page.go_to_payment_cards()


    payment_cards.add_card_button.click()
    expect(payment_cards.dialog).to_be_visible()


    payment_cards.button_cancel.click()
    expect(payment_cards.dialog).to_be_hidden()
    expect(payment_cards.empty_title).to_be_visible()
    expect(payment_cards.empty_description).to_be_visible()




def test_close_add_card_dialog(logged_in):
    dashboard_page = logged_in
    payment_cards = dashboard_page.go_to_payment_cards()


    payment_cards.add_card_button.click()
    expect(payment_cards.dialog).to_be_visible()


    payment_cards.button_close.click()
    expect(payment_cards.dialog).to_be_hidden()
    expect(payment_cards.empty_title).to_be_visible()
    expect(payment_cards.empty_description).to_be_visible()


def test_add_payment_card_api():
    card = add_payment_card(
        cardholder_name="Naomi Pik",
        card_number="4242424242424242",
        expiry="11/29",
        cvv="353"
    )


    try:
        assert card is not None
        assert card["cardholder_name"] == "Naomi Pik"
        assert card["last_four_digits"] == "4242"


    finally:
        if card is not None:
            delete_payment_card(card["id"])




def test_delete_payment_card_api():
    card = None


    try:
        card = add_payment_card(
            cardholder_name="Naomi Pik",
            card_number="4242424242424242",
            expiry="11/29",
            cvv="353"
        )


        deleted_card = delete_payment_card(card["id"])


        assert deleted_card[0]["id"] == card["id"]


        remaining_card = get_payment_card(card["id"])
        assert remaining_card == []


    finally:
        if card is not None:
            remaining_card = get_payment_card(card["id"])


            if remaining_card:
                delete_payment_card(card["id"])


def test_get_payment_card_api():
    card = add_payment_card(
        cardholder_name="Naomi Pik",
        card_number="4242424242424242",
        expiry="11/29",
        cvv="353"
    )


    try:
        saved_card = get_payment_card(card["id"])


        assert saved_card[0]["id"] == card["id"]
        assert saved_card[0]["cardholder_name"] == "Naomi Pik"
        assert saved_card[0]["card_brand"] == "visa"
        assert saved_card[0]["last_four_digits"] == "4242"
        assert saved_card[0]["expiration_month"] == 11
        assert saved_card[0]["expiration_year"] == 2029


    finally:
        remaining_card = get_payment_card(card["id"])
    
        if remaining_card:
            delete_payment_card(card["id"])


@pytest.mark.parametrize("cardholder_name", ["", "A", "A" * 101])
def test_add_payment_card_with_invalid_name(cardholder_name):
    payload = {
        "cardholderName": cardholder_name,
        "cardNumber": "4242424242424242",
        "expiry": "11/29",
        "cvv": "353"
    }


    response = send_payment_card_validation_request(payload)


    assert response.status_code == 400
    assert response.json()["error"] == "VALIDATION_FAILED"
    assert response.json()["fields"]["cardholderName"] == "Cardholder name must be 2–100 characters."


@pytest.mark.parametrize("card_number",["", "123", "12345678901234567890", "4242424242424243", "dfsdfsd"])
def test_add_payment_card_with_invalid_number(card_number):
    payload = {
            "cardholderName": "Naomi Pik",
            "cardNumber": card_number,
            "expiry": "11/29",
            "cvv": "353"
        }
    
    response = send_payment_card_validation_request(payload)




    assert response.status_code == 400
    error_message = response.json()["fields"]["cardNumber"]
    if card_number in ["", "dfsdfsd"]:
        assert error_message == "Card number may only contain digits."


    elif card_number in ["123", "12345678901234567890"]:
        assert error_message == "Card number has an invalid length for Card."
    
    elif card_number == "4242424242424243":
        assert error_message == "Card number is not valid (checksum failed)."




@pytest.mark.parametrize("expiry", ["", "invalid", "13/29", "10/25"])
def test_add_payment_card_with_invalid_expiry(expiry):
    payload = {
        "cardholderName": "Naomi Pik",
        "cardNumber": "4242424242424242",
        "expiry": expiry,
        "cvv": "353"
    }


    response = send_payment_card_validation_request(payload)
    


    assert response.status_code == 400
    assert response.json()["error"] == "VALIDATION_FAILED"  


    error_message = response.json()["fields"]["expiry"]
    if expiry == "10/25":
        assert error_message == "This card has expired."
    else:
        assert error_message == "Expiry must be in MM/YY format."


@pytest.mark.parametrize("cvv", ["", "12", "abc"])
def test_add_payment_card_with_invalid_cvv(cvv):
    payload = {
    "cardholderName": "Naomi Pik",
    "cardNumber": "4242424242424242",
    "expiry": "11/29",
    "cvv": cvv
}
    response = send_payment_card_validation_request(payload)






    assert response.status_code == 400
    assert response.json()["error"] == "VALIDATION_FAILED"  


    error_message = response.json()["fields"]["cvv"]
    assert error_message == "CVV must be 3 digits."




def test_add_payment_card_with_multiple_invalid_fields():
    payload = {
    "cardholderName": "",
    "cardNumber": "123",
    "expiry": "invalid",
    "cvv": "12"
}
    response = send_payment_card_validation_request(payload)




    assert response.status_code == 400
    assert response.json()["error"] == "VALIDATION_FAILED"


    fields = response.json()["fields"]


    assert fields["cardholderName"] == "Cardholder name must be 2–100 characters."
    assert fields["cardNumber"] == "Card number has an invalid length for Card."
    assert fields["expiry"] == "Expiry must be in MM/YY format."
    assert fields["cvv"] == "CVV must be 3 digits."






@pytest.mark.parametrize("cardholder_name, expected_errors, expected_message", [
    ("", 1, "Cardholder name must be 2–100 characters."),
    ("A", 1, "Cardholder name must be 2–100 characters."),
])
def test_cardholder_name_validation_ui(logged_in, cardholder_name, expected_errors, expected_message):
    dashboard_page = logged_in
    payment_cards = dashboard_page.go_to_payment_cards()


    payment_cards.click_add_card()


    payment_cards.cardholder_name.fill(cardholder_name)
    payment_cards.card_number.fill("4242424242424242")
    payment_cards.expiry.fill("11/29")
    payment_cards.cvv.fill("323")
    


    payment_cards.button_add_card_dialog.click()


    expect(payment_cards.field_errors).to_have_count(expected_errors)
    expect(payment_cards.field_errors).to_have_text(expected_message)




@pytest.mark.parametrize("card_number, expected_errors, expected_message", [
    ("123", 1, "Card number has an invalid length for Card."),
    ("4242424242424243", 1, "Card number is not valid (checksum failed)."),
])
def test_card_number_validation_ui(logged_in, card_number, expected_errors, expected_message):    
    dashboard_page = logged_in
    payment_cards = dashboard_page.go_to_payment_cards()


    payment_cards.click_add_card()


    payment_cards.cardholder_name.fill("Naomi Pik")
    payment_cards.card_number.fill(card_number)
    payment_cards.expiry.fill("11/29")
    payment_cards.cvv.fill("353")


    payment_cards.button_add_card_dialog.click()


    expect(payment_cards.field_errors).to_have_count(expected_errors)
    expect(payment_cards.field_errors).to_have_text(expected_message)




@pytest.mark.parametrize("expiry, expected_errors, expected_message", [
    ("11/11", 1, "This card has expired."),
    ("22/22", 1, "Expiry must be in MM/YY format."),
    ("", 1, "Expiry must be in MM/YY format.")
])
def test_expiry_validation_ui(logged_in, expiry, expected_errors, expected_message):    
    dashboard_page = logged_in
    payment_cards = dashboard_page.go_to_payment_cards()


    payment_cards.click_add_card()


    payment_cards.cardholder_name.fill("Naomi Pik")
    payment_cards.card_number.fill("4242424242424242")
    payment_cards.expiry.fill(expiry)
    payment_cards.cvv.fill("353")


    payment_cards.button_add_card_dialog.click()


    expect(payment_cards.field_errors).to_have_count(expected_errors)
    expect(payment_cards.field_errors).to_have_text(expected_message)










@pytest.mark.parametrize("cvv, expected_errors, expected_message", [
    ("1", 1, "CVV must be 3 digits."),
    ("12", 1, "CVV must be 3 digits."),
    ("", 1, "CVV must be 3 digits.")
])
def test_cvv_validation_ui(logged_in, cvv, expected_errors, expected_message):    
    dashboard_page = logged_in
    payment_cards = dashboard_page.go_to_payment_cards()


    payment_cards.click_add_card()


    payment_cards.cardholder_name.fill("Naomi Pik")
    payment_cards.card_number.fill("4242424242424242")
    payment_cards.expiry.fill("11/30")
    payment_cards.cvv.fill(cvv)


    payment_cards.button_add_card_dialog.click()


    expect(payment_cards.field_errors).to_have_count(expected_errors)
    expect(payment_cards.field_errors).to_have_text(expected_message)