# import pytest

# from config import BASE_URL, PASSWORD, USER
# from pages.login_page import LoginPage


# @pytest.fixture
# def login_page(page):
#     lp = LoginPage(page)
#     lp.open(BASE_URL)
#     page.wait_for_load_state("networkidle")
#     return lp


# @pytest.fixture
# def logged_in(login_page):
#     # returns DashboardPage
#     return login_page.login_successfully(USER, PASSWORD)


# @pytest.fixture
# def logged_in_conversion(login_page):
#     dashboard = login_page.login_successfully(USER, PASSWORD)
#     dashboard.page.wait_for_load_state("networkidle")
#     return dashboard


import pytest
import os

from config import BASE_URL, PASSWORD, USER, VALID_EMAIL, VALID_PASSWORD
from pages.login_page import LoginPage
from utilities.backend.transaction_api import send_funds
from utilities.backend.transaction_history_api import get_transaction_history
from utilities.consts import CURENCY
from utilities.backend.wallets_api import get_available_transfer_currency
from utilities.backend.notifications_api import get_notifications


@pytest.fixture
def login_page(page):
    lp = LoginPage(page)
    lp.open(BASE_URL)
    page.wait_for_load_state("networkidle")
    return lp


@pytest.fixture
def logged_in(login_page):
    # returns DashboardPage
    return login_page.login_successfully(USER, PASSWORD)


@pytest.fixture
def logged_in_conversion(login_page):
    dashboard = login_page.login_successfully(USER, PASSWORD)
    dashboard.page.wait_for_load_state("networkidle")
    return dashboard


@pytest.fixture
def transaction_history_page(logged_in):
    """
    Provide an authenticated Transaction History page
    for each UI test.


    Reuse the existing login fixture to avoid
    duplicating authentication logic.
    """


    # Navigate to the Transaction History page.
    return logged_in.go_to_transaction_history()


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    """
    Configure a consistent browser locale and timezone
    across local and CI test environments.
    """


    return {
        **browser_context_args,
        "locale": "he-IL",
        "timezone_id": "Asia/Jerusalem",
    }


@pytest.fixture(scope="session")
def transaction_test_data():
    """Create outgoing and incoming test transfers
    between two dedicated test accounts."""


    primary_email = os.environ["BACKEND_EMAIL"]
    secondary_email = os.environ["TEST_RECIPIENT_EMAIL"]
    secondary_password = os.environ["TEST_RECIPIENT_PASSWORD"]


    assert primary_email != secondary_email, (
        "Two different test accounts are required"
    )


    sent_transfer = send_funds(
        user_mail=secondary_email,
        amount=100,
        currency=CURENCY.ILS
    )


    received_transfer = send_funds(
        user_mail=primary_email,
        amount=100,
        currency=CURENCY.ILS,
        email=secondary_email,
        password=secondary_password
    )


    return {
        "sent_transfer": sent_transfer,
        "received_transfer": received_transfer
    }


@pytest.fixture
def notifications_page(logged_in):
    """Provide an authenticated Notifications page for each UI test."""


    return logged_in.go_to_notifications()


@pytest.fixture
def notification_test_data():
    """Create an incoming simulated transfer with independent test data."""


    recipient_email = os.environ["BACKEND_EMAIL"]
    recipient_password = os.environ["BACKEND_PASSWORD"]


    sender_email = os.environ["TEST_RECIPIENT_EMAIL"]
    sender_password = os.environ["TEST_RECIPIENT_PASSWORD"]


    assert sender_email != recipient_email, (
        "Two different test accounts are required"
    )


    sender_auth = {
        "email": sender_email,
        "password": sender_password
    }


    recipient_auth = {
        "email": recipient_email,
        "password": recipient_password
    }


    amount_minor = 100


    # Select a currency dynamically based on available wallets.
    currency = get_available_transfer_currency(
        recipient_email,
        recipient_password,
        amount_minor=amount_minor,
        **sender_auth
    )


    if currency is None:
        pytest.skip("No funded shared currency available")


    # Capture notification IDs before the transfer.
    sender_before = {
        item["id"]
        for item in get_notifications(**sender_auth)
    }


    recipient_before = {
        item["id"]
        for item in get_notifications(**recipient_auth)
    }


    # Create a simulated incoming transfer.
    transfer = send_funds(
        user_mail=recipient_email,
        amount=amount_minor,
        currency=currency,
        **sender_auth
    )


    assert transfer, "Transfer execution returned no data"


    return {
        "sender_auth": sender_auth,
        "recipient_auth": recipient_auth,
        "sender_before": sender_before,
        "recipient_before": recipient_before,
        "sender_email": sender_email,
        "amount_minor": amount_minor,
        "currency": currency,
        "transfer": transfer
    }


@pytest.fixture
def wallets_page(logged_in):
    """Provide an authenticated Wallets page for each test."""


    return logged_in.go_to_wallets()


@pytest.fixture
def conversion(wallets_page):
    """Provide the conversion calculator from the Wallets page."""


    return wallets_page.get_conversion()


@pytest.fixture
def wallet_test_auth():
    """Provide credentials for the dedicated wallet test account."""


    return {
        "email": os.environ["WALLET_TEST_EMAIL"],
        "password": os.environ["WALLET_TEST_PASSWORD"],
    }


@pytest.fixture
def wallet_creation_page(login_page, wallet_test_auth):
    """Provide an authenticated Wallets page for wallet creation tests."""


    # Log in using the dedicated wallet test account.
    dashboard = login_page.login_successfully(
        wallet_test_auth["email"],
        wallet_test_auth["password"]
    )


    # Navigate to the Wallets page.
    wallets = dashboard.go_to_wallets()


    wallets.wait_until_loaded()


    return wallets



