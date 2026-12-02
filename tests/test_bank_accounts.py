# from playwright.sync_api import expect
# from tests.bank_accounts_helpers import create_bank_account




# def test_bank_accounts_heading(logged_in):
#     dashboard_page=logged_in
#     bank_accounts_page = dashboard_page.go_to_bank_accounts()
   
#      # Assert
#     expect(bank_accounts_page.main_heading).to_be_visible()
#     expect(bank_accounts_page.page_subtitle).to_be_visible()
#     expect(bank_accounts_page.info_alert).to_be_visible()
#     expect(bank_accounts_page.button_add_account).to_be_visible()
#     expect(bank_accounts_page.button_add_account).to_be_enabled()


# def test_add_and_delete_bank_account(logged_in):


#     dashboard_page=logged_in
#     bank_accounts_page = dashboard_page.go_to_bank_accounts()
#     bank_accounts_page.click_add_account()
    




#     expect(bank_accounts_page.dialog).to_be_visible()
#     expect(bank_accounts_page.main_heading_dialog).to_be_visible()
#     expect(bank_accounts_page.second_heading).to_be_visible()
#     expect(bank_accounts_page.account_holder_name).to_be_editable()
#     expect(bank_accounts_page.bank_name).to_be_editable()
#     expect(bank_accounts_page.country).to_be_visible()
#     bank_accounts_page.country.click()
#     expected_countries = [
#         "Israel",
#         "United States",
#         "United Kingdom",
#         "Germany",
#         "France",
#         "Spain",
#         "Italy",
#         "Netherlands",
#         "Belgium",
#         "Austria",
#         "Switzerland",
#         "Ireland",
#         "Portugal",
#         "Sweden",
#         "Norway",
#         "Denmark",
#         "Finland",
#         "Poland",
#         "Canada",
#         "Australia"
#     ]


#     for expected_country in expected_countries:
#         expect(
#             bank_accounts_page.page.get_by_role(
#                 "option", name=expected_country, exact=True
#             )
#         ).to_be_visible()
#     bank_accounts_page.page.keyboard.press("Escape")
#     expect(bank_accounts_page.currency).to_be_visible()
#     bank_accounts_page.currency.click()
#     expected_currencies = [
#     "ILS",
#     "USD",
#     "EUR",
#     "GBP"
#     ]


#     for expected_currency in expected_currencies:
#         expect(
#         bank_accounts_page.page.get_by_role(
#             "option", name=expected_currency, exact=True
#         )
#     ).to_be_visible()
#     bank_accounts_page.page.keyboard.press("Escape")
#     expect(bank_accounts_page.iban_or_account_number).to_be_editable()
#     expect(bank_accounts_page.iban_or_account_number_paragraph).to_be_visible()




#     bank_account, bank_name = create_bank_account(bank_accounts_page)


#     print("Created account:", bank_name)


#     expect(bank_accounts_page.dialog).to_be_hidden()
#     expect(bank_account).to_be_visible()
#     expect(bank_account).to_contain_text(bank_name)
#     expect(bank_account).to_contain_text("Israel")
#     expect(bank_account).to_contain_text("ILS")
#     expect(bank_account).to_contain_text("Naomi Pik")




#     bank_accounts_page.remove_account_bank(bank_account)


#     expect(bank_accounts_page.confirm_delete_dialog).to_be_visible()
#     expect(bank_accounts_page.confirm_delete_button).to_be_visible()
#     expect(bank_accounts_page.confirm_delete_button).to_be_enabled()




#     with bank_accounts_page.page.expect_response(
#         lambda response: response.request.method == "DELETE"
#     ) as response_info:
#         bank_accounts_page.confirm_delete_button.click()


#     response = response_info.value


#     print("Created account:", bank_name)
#     print("Delete status:", response.status)
#     print("Delete URL:", response.url)


#     expect(bank_accounts_page.confirm_delete_dialog).to_be_hidden()
#     expect(bank_account).to_be_hidden()
#     # bank_accounts_page.confirm_delete_button.click()
#     expect(bank_accounts_page.confirm_delete_dialog).to_be_hidden()
#     expect(bank_account).to_be_hidden()




    
    


# def test_other_buttons_in_dialog(logged_in):




#     dashboard_page=logged_in
#     bank_accounts_page = dashboard_page.go_to_bank_accounts()




#     bank_accounts_page.click_add_account()


#     expect(bank_accounts_page.dialog).to_be_visible()
    
#     expect(bank_accounts_page.button_cancel).to_be_visible()
#     expect(bank_accounts_page.button_cancel).to_be_enabled()
#     bank_accounts_page.button_cancel.click()
#     expect(bank_accounts_page.dialog).to_be_hidden()




#     bank_accounts_page.click_add_account()
    
#     expect(bank_accounts_page.dialog).to_be_visible()


    
#     expect(bank_accounts_page.button_close).to_be_visible()
#     expect(bank_accounts_page.button_close).to_be_enabled()
#     bank_accounts_page.button_close.click()
#     expect(bank_accounts_page.dialog).to_be_hidden()




# def test_cancel_delete_bank_account(logged_in):


#     dashboard_page=logged_in
#     bank_accounts_page = dashboard_page.go_to_bank_accounts()


#     bank_account, bank_name = create_bank_account(bank_accounts_page)


#     bank_accounts_page.remove_account_bank(bank_account)
#     expect(bank_accounts_page.confirm_delete_dialog).to_be_visible()
#     bank_accounts_page.confirm_delete_dialog.get_by_role(
#         "button", name="Cancel"
#     ).click()
    
#     expect(bank_accounts_page.confirm_delete_dialog).to_be_hidden()
#     expect(bank_account).to_be_visible()






#     # Cleanup - delete the test account
#     bank_accounts_page.remove_account_bank(bank_account)


#     expect(bank_accounts_page.confirm_delete_dialog).to_be_visible()


#     with bank_accounts_page.page.expect_response(
#         lambda response: response.request.method == "DELETE"
#     ) as response_info:
#         bank_accounts_page.confirm_delete_button.click()


#     assert response_info.value.status in [200, 204]
#     expect(bank_accounts_page.confirm_delete_dialog).to_be_hidden()
#     expect(bank_account).to_be_hidden()



from playwright.sync_api import expect
from tests.bank_accounts_helpers import create_bank_account
from utilities.backend.bank_accounts_api import add_bank_account, send_bank_account_validation_request
import requests
import pytest






def test_bank_accounts_heading(logged_in):
    bank_accounts_page = logged_in.go_to_bank_accounts()


    expect(bank_accounts_page.main_heading).to_be_visible()
    expect(bank_accounts_page.page_subtitle).to_be_visible()
    expect(bank_accounts_page.info_alert).to_be_visible()
    expect(bank_accounts_page.button_add_account).to_be_visible()
    expect(bank_accounts_page.button_add_account).to_be_enabled()




def test_add_bank_account_dialog(logged_in):
    bank_accounts_page = logged_in.go_to_bank_accounts()
    bank_accounts_page.click_add_account()


    expect(bank_accounts_page.dialog).to_be_visible()
    expect(bank_accounts_page.main_heading_dialog).to_be_visible()
    expect(bank_accounts_page.second_heading).to_be_visible()
    expect(bank_accounts_page.account_holder_name).to_be_editable()
    expect(bank_accounts_page.bank_name).to_be_editable()
    expect(bank_accounts_page.country).to_be_visible()


    bank_accounts_page.country.click()


    expected_countries = [
        "Israel", "United States", "United Kingdom", "Germany",
        "France", "Spain", "Italy", "Netherlands", "Belgium",
        "Austria", "Switzerland", "Ireland", "Portugal", "Sweden",
        "Norway", "Denmark", "Finland", "Poland", "Canada", "Australia"
    ]


    for expected_country in expected_countries:
        expect(
            bank_accounts_page.page.get_by_role(
                "option", name=expected_country, exact=True
            )
        ).to_be_visible()


    bank_accounts_page.page.keyboard.press("Escape")


    expect(bank_accounts_page.currency).to_be_visible()
    bank_accounts_page.currency.click()


    expected_currencies = ["ILS", "USD", "EUR", "GBP"]


    for expected_currency in expected_currencies:
        expect(
            bank_accounts_page.page.get_by_role(
                "option", name=expected_currency, exact=True
            )
        ).to_be_visible()


    bank_accounts_page.page.keyboard.press("Escape")


    expect(bank_accounts_page.iban_or_account_number).to_be_editable()
    expect(bank_accounts_page.iban_or_account_number_paragraph).to_be_visible()




def test_add_bank_account(logged_in):
    bank_accounts_page = logged_in.go_to_bank_accounts()


    bank_account, bank_name = create_bank_account(bank_accounts_page)


    expect(bank_accounts_page.dialog).to_be_hidden()
    expect(bank_account).to_be_visible()
    expect(bank_account).to_contain_text(bank_name)
    expect(bank_account).to_contain_text("Israel")
    expect(bank_account).to_contain_text("ILS")
    expect(bank_account).to_contain_text("Naomi Pik")


    bank_accounts_page.remove_account_bank(bank_account)


    expect(bank_accounts_page.confirm_delete_dialog).to_be_visible()


    with bank_accounts_page.page.expect_response(
        "**/rest/v1/bank_accounts**"
    ):
        bank_accounts_page.confirm_delete_button.click()


    expect(bank_accounts_page.confirm_delete_dialog).to_be_hidden()
    expect(bank_account).to_be_hidden()


def test_delete_bank_account(logged_in):
    bank_accounts_page = logged_in.go_to_bank_accounts()


    bank_account, _ = create_bank_account(bank_accounts_page)


    bank_accounts_page.remove_account_bank(bank_account)


    expect(bank_accounts_page.confirm_delete_dialog).to_be_visible()
    expect(bank_accounts_page.confirm_delete_button).to_be_visible()
    expect(bank_accounts_page.confirm_delete_button).to_be_enabled()


    with bank_accounts_page.page.expect_response(
    "**/rest/v1/bank_accounts**"
    ) as response_info:
        bank_accounts_page.confirm_delete_button.click()


    response = response_info.value
    assert response.status in [200, 204]


    expect(bank_accounts_page.confirm_delete_dialog).to_be_hidden()
    expect(bank_account).to_be_hidden()




def test_other_buttons_in_dialog(logged_in):
    bank_accounts_page = logged_in.go_to_bank_accounts()


    bank_accounts_page.click_add_account()


    expect(bank_accounts_page.dialog).to_be_visible()
    expect(bank_accounts_page.button_cancel).to_be_visible()
    expect(bank_accounts_page.button_cancel).to_be_enabled()


    bank_accounts_page.button_cancel.click()
    expect(bank_accounts_page.dialog).to_be_hidden()


    bank_accounts_page.click_add_account()


    expect(bank_accounts_page.dialog).to_be_visible()
    expect(bank_accounts_page.button_close).to_be_visible()
    expect(bank_accounts_page.button_close).to_be_enabled()


    bank_accounts_page.button_close.click()
    expect(bank_accounts_page.dialog).to_be_hidden()




def test_cancel_delete_bank_account(logged_in):
    bank_accounts_page = logged_in.go_to_bank_accounts()


    bank_account, _ = create_bank_account(bank_accounts_page)


    bank_accounts_page.remove_account_bank(bank_account)


    expect(bank_accounts_page.confirm_delete_dialog).to_be_visible()


    bank_accounts_page.confirm_delete_dialog.get_by_role(
        "button", name="Cancel"
    ).click()


    expect(bank_accounts_page.confirm_delete_dialog).to_be_hidden()
    expect(bank_account).to_be_visible()


    # Cleanup - delete the test account
    bank_accounts_page.remove_account_bank(bank_account)


    expect(bank_accounts_page.confirm_delete_dialog).to_be_visible()


    with bank_accounts_page.page.expect_response(
        "**/rest/v1/bank_accounts**"
    ) as response_info:
        bank_accounts_page.confirm_delete_button.click()


    assert response_info.value.status in [200, 204]


    expect(bank_accounts_page.confirm_delete_dialog).to_be_hidden()
    expect(bank_account).to_be_hidden()






@pytest.mark.parametrize("account_holder_name", ["", "A", "123"])
def test_add_bank_account_with_invalid_name(account_holder_name):
    payload = {
        "accountHolderName": account_holder_name,
        "bankName": "Naomi",
        "country": "IL",
        "currency": "ILS",
        "accountIdentifier": "1234567890"
    }


    response = send_bank_account_validation_request(payload)
    error_message = response.json()["fields"]["accountHolderName"]


    if account_holder_name in ["", "A"]:
        assert error_message == "Account holder name must be 2–100 characters."
    
    elif account_holder_name == "123":
        assert error_message == "Account holder name may only contain letters, spaces, and . ' -"
        
@pytest.mark.parametrize("bank_name",["", "1"])
def test_add_bank_account_with_invalid_bank_name(bank_name):
        payload = {
                "accountHolderName": "Naomi",
                "bankName": bank_name,
                "country": "IL",
                "currency": "ILS",
                "accountIdentifier": "1234567890"
            }
        response = send_bank_account_validation_request(payload)
        assert response.status_code == 400
        assert response.json()["error"] == "VALIDATION_FAILED"
        assert response.json()["fields"]["bankName"] == "Bank name must be 2–100 characters."
        






@pytest.mark.parametrize("country", [""])
def test_add_bank_account_with_invalid_country(country):
    payload = {
        "accountHolderName": "Naomi",
        "bankName": "P",
        "country": country,
        "currency": "ILS",
        "accountIdentifier": "1234567890"
    }


    response = send_bank_account_validation_request(payload)
    assert response.status_code == 400
    assert response.json()["error"] == "VALIDATION_FAILED"
    assert response.json()["fields"]["country"] == "Choose a supported country."


@pytest.mark.parametrize("currency", [""])
def test_add_bank_account_with_invalid_currency(currency):
    payload = {
            "accountHolderName": "Naomi",
            "bankName": "P",
            "country": "IL",
            "currency": currency,
            "accountIdentifier": "1234567890"
    }


    response = send_bank_account_validation_request(payload)
    assert response.status_code == 400
    assert response.json()["error"] == "VALIDATION_FAILED"
    assert response.json()["fields"]["currency"] == "Choose a supported currency."




@pytest.mark.parametrize("account_identifier", ["","123", "dddd"])
def test_add_bank_account_with_invalid_account_identifier(account_identifier):
    payload = {
            "accountHolderName": "Naomi",
            "bankName": "P",
            "country": "IL",
            "currency": "ILS",
            "accountIdentifier": account_identifier
    }


    response = send_bank_account_validation_request(payload)
    error_message = response.json()["fields"]["accountIdentifier"]


    if account_identifier in ["", "123"]:
        assert error_message == "Enter an IBAN or an account number of 4–20 digits."
    
    elif account_identifier == "dddd":
        assert error_message == "IBAN format is not valid."










def test_add_bank_account_with_multiple_invalid_fields():
    payload = {
               "accountHolderName": "123",
               "bankName": "1",
               "country": "",
               "currency": "",
               "accountIdentifier": "22"
       }
    response = send_bank_account_validation_request(payload)




    assert response.status_code == 400
    assert response.json()["error"] == "VALIDATION_FAILED"


    fields = response.json()["fields"]


    assert fields["accountHolderName"] == "Account holder name may only contain letters, spaces, and . ' -"
    assert fields["bankName"] == "Bank name must be 2–100 characters."
    assert fields["country"] == "Choose a supported country."
    assert fields["currency"] == "Choose a supported currency."
    assert fields["accountIdentifier"] == "Enter an IBAN or an account number of 4–20 digits."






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