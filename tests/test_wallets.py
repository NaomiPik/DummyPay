   
#     wallets = logged_in.go_to_wallets()

#     currencies = ["ILS", "EUR", "USD", "GBP"]

#     for currency in currencies:
#         # Read the displayed balance
#         balance_text = wallets.get_wallet_balance(currency)

#         print(f"{currency} balance: {balance_text}")

#         # Verify numeric format with up to 2 decimal places
#         match = re.search(
#             r"-?\d{1,3}(?:,\d{3})*(?:\.\d{1,2})?|-?\d+(?:\.\d{1,2})?",
#             balance_text
#         )

#         assert match is not None, (
#             f"Invalid balance format for {currency}: "
#             f"{balance_text}"
#         )

#         # Convert the extracted value to Decimal
#         amount = Decimal(
#             match.group().replace(",", "")
#         )

#         # Verify balance is non-negative
#         assert amount >= 0, (
#             f"Negative balance found for {currency}: "
#             f"{amount}"
#         )

# def test_WAL_006_wallets_are_unique(logged_in):
#     """
#     WAL-006: Verify that each currency wallet
#     appears exactly once with the correct name.
#     """

#     wallets = logged_in.go_to_wallets()

#     # Expected currencies and wallet names
#     expected_wallets = {
#         "ILS": "Israeli Shekel",
#         "EUR": "Euro",
#         "USD": "US Dollar",
#         "GBP": "British Pound"
#     }

#     # Verify that every wallet appears exactly once
#     for currency, name in expected_wallets.items():

#         wallet_title = wallets.get_wallet_title(currency)

#         # Verify the wallet is visible
#         expect(wallet_title).to_be_visible()

#         # Verify exactly one wallet exists
#         expect(wallet_title).to_have_count(1)

#         # Verify the exact currency code and name
#         expect(wallet_title).to_have_text(
#             f"{currency} · {name}"
#         )

#         print(f"Verified unique wallet: {currency} - {name}")

# def test_WAL_007_navigate_away_and_back(logged_in):
#     """
#     WAL-007: Verify wallets remain visible
#     after navigating away and returning.
#     """

#     wallets = logged_in.go_to_wallets()

#     expected_currencies = ["ILS", "EUR", "USD", "GBP"]

#     # Step 1: Verify wallets before navigation
#     for currency in expected_currencies:
#         expect(wallets.get_wallet_title(currency)).to_be_visible()

#     # Step 2: Navigate back to the previous page
#     wallets.page.go_back()

#     # Step 3: Navigate forward to Wallets again
#     wallets.page.go_forward()

#     # Step 4: Verify all wallets are still visible
#     for currency in expected_currencies:
#         expect(wallets.get_wallet_title(currency)).to_be_visible()

#     print("All wallets remained visible after navigation.")

# def test_WAL_008_balances_after_navigation(logged_in):
#     """
#     WAL-008: Verify that wallet balances remain unchanged
#     after navigating away and returning to Wallets.
#     """

#     wallets = logged_in.go_to_wallets()

#     # Step 1: Capture balances before navigation
#     balances_before = wallets.get_all_wallet_balances()

#     print(f"Balances before: {balances_before}")

#     # Step 2: Navigate away from Wallets
#     wallets.page.go_back()

#     # Step 3: Return to Wallets
#     wallets.page.go_forward()

#     # Step 4: Verify all wallets are visible
#     for currency in ["ILS", "EUR", "USD", "GBP"]:
#         expect(wallets.get_wallet_title(currency)).to_be_visible()

#     # Step 5: Capture balances after navigation
#     balances_after = wallets.get_all_wallet_balances()

#     print(f"Balances after: {balances_after}")

#     # Step 6: Compare balances
#     assert balances_before == balances_after, (
#         f"Wallet balances changed after navigation.\n"
#         f"Before: {balances_before}\n"
#         f"After: {balances_after}"
#     )

# def test_WAL_009_wallets_stable_after_multiple_refreshes(logged_in):
#     """
#     WAL-009: Verify that wallet balances and wallet
#     visibility remain stable after multiple page refreshes.
#     """

#     wallets = logged_in.go_to_wallets()

#     expected_currencies = ["ILS", "EUR", "USD", "GBP"]

#     # Capture initial balances
#     balances_before = wallets.get_all_wallet_balances()

#     # Refresh the page three times
#     for refresh_number in range(1, 4):

#         wallets.page.reload()

#         # Verify all wallets are visible
#         for currency in expected_currencies:
#             expect(
#                 wallets.get_wallet_title(currency)
#             ).to_be_visible(timeout=10000)

#         # Read balances after refresh
#         balances_after = wallets.get_all_wallet_balances()

#         print(
#             f"Refresh {refresh_number}: {balances_after}"
#         )

#         # Verify balances remain unchanged
#         assert balances_after == balances_before, (
#             f"Balances changed after refresh "
#             f"{refresh_number}.\n"
#             f"Before: {balances_before}\n"
#             f"After: {balances_after}"
#         )

# def test_WAL_010_total_balance_calculation(logged_in):
#     """
#     WAL-010: Verify that the total balance in ILS
#     equals the ILS wallet balance when all foreign
#     currency wallets have zero balance.
#     """

#     import re
#     from decimal import Decimal

#     wallets = logged_in.go_to_wallets()

#     # Step 1: Read all wallet balances
#     balances = wallets.get_all_wallet_balances()

#     def parse_amount(text):
#         value = re.sub(r"[^\d.-]", "", text)
#         return Decimal(value.replace(",", ""))

#     ils_balance = parse_amount(balances["ILS"])

#     foreign_balances = {
#         currency: parse_amount(balances[currency])
#         for currency in ["EUR", "USD", "GBP"]
#     }

#     # Step 2: Verify foreign currency balances are zero
#     for currency, amount in foreign_balances.items():
#         assert amount == Decimal("0.00"), (
#             f"Test precondition failed: "
#             f"{currency} balance is {amount}, expected 0.00"
#         )

   

    


import re
import pytest
from decimal import Decimal
from collections import Counter
from config import USER, PASSWORD
from utilities.consts import CURENCY
from playwright.sync_api import expect
from utilities.backend.wallets_api import (
    get_all_wallets,
    get_wallet_summary
)


def test_wal_001_wallets_page_loads(wallets_page):
    """Verify that the Wallets page and its main components load."""


    # Arrange
    wallets = wallets_page


    # Wait for the main page components.
    wallets.wait_until_loaded()


    # Assert: Verify the page URL.
    expect(wallets.page).to_have_url(
        re.compile(r"/wallets$")
    )


    # Verify the main page components.
    expect(wallets.heading).to_be_visible()
    expect(wallets.description).to_be_visible()
    expect(wallets.add_wallet_button).to_be_visible()
    expect(wallets.total_balance_label).to_be_visible()
    expect(wallets.conversion_heading).to_be_visible()
    expect(wallets.exchange_rates_heading).to_be_visible()


def test_wal_002_wallets_match_api_records(wallets_page):
    """Verify that displayed wallets match the authenticated account's API records."""


    # Arrange
    wallets = wallets_page


    # Retrieve wallets using the same account as the UI.
    api_wallets = get_all_wallets(
        email=USER,
        password=PASSWORD
    )


    expected_currencies = [
        wallet["currency"]
        for wallet in api_wallets
    ]


    # Wait for the Wallets page to load.
    wallets.wait_until_loaded()


    # Verify that each supported currency appears as expected.
    for currency in wallets.WALLET_NAMES:


        expected_count = expected_currencies.count(currency)


        expect(
            wallets.get_wallet_title(currency)
        ).to_have_count(
            expected_count,
            timeout=15000
        )


    # Act: Retrieve the displayed wallet currencies.
    actual_currencies = wallets.get_displayed_wallet_currencies()


    # Assert: Verify that no wallets are missing or unexpected.
    assert Counter(actual_currencies) == Counter(expected_currencies), (
        f"Wallet mismatch: expected {expected_currencies}, "
        f"got {actual_currencies}"
    )


    # Verify that the total number of displayed wallet cards is correct.
    expect(
        wallets.page.get_by_text(
            "Available balance",
            exact=True
        )
    ).to_have_count(len(api_wallets))


    # Verify that each currency has only one wallet.
    assert len(actual_currencies) == len(set(actual_currencies)), (
        "Duplicate wallet currencies detected"
    )


def test_wal_003_wallet_balances_accuracy(wallets_page):
    """Verify that each displayed wallet balance matches the API."""


    # Arrange
    wallets = wallets_page


    # Retrieve wallet records for the authenticated UI account.
    api_wallets = get_all_wallets(
        email=USER,
        password=PASSWORD
    )


    wallets.wait_until_loaded()


    # Verify that all expected wallet cards are loaded.
    expect(
        wallets.page.get_by_text(
            "Available balance",
            exact=True
        )
    ).to_have_count(
        len(api_wallets),
        timeout=15000
    )


    # Act & Assert: Validate each existing wallet dynamically.
    for api_wallet in api_wallets:


        currency = api_wallet["currency"]


        # Convert minor currency units into major units.
        expected_balance = (
            Decimal(api_wallet["balance_minor"])
            / Decimal("100")
        )


        # Verify that the corresponding wallet is visible.
        expect(
            wallets.get_wallet_title(currency)
        ).to_be_visible(timeout=15000)


        # Retrieve the actual displayed balance.
        actual_balance = wallets.get_wallet_balance_amount(
            currency
        )


        # Compare the UI balance against the backend value.
        assert actual_balance == expected_balance, (
            f"Balance mismatch for {currency}: "
            f"Expected {expected_balance}, "
            f"got {actual_balance}"
        )


def test_wal_004_wallet_balance_format(wallets_page):
    """Verify that each wallet balance uses the correct currency format."""


    # Arrange
    wallets = wallets_page


    # Define the expected symbols for supported currencies.
    currency_symbols = {
        "ILS": "₪",
        "USD": "$",
        "EUR": "€",
        "GBP": "£",
    }


    # Retrieve existing wallets for the authenticated account.
    api_wallets = get_all_wallets(
        email=USER,
        password=PASSWORD
    )


    wallets.wait_until_loaded()


    # Verify that all expected wallet cards are loaded.
    expect(
        wallets.page.get_by_text(
            "Available balance",
            exact=True
        )
    ).to_have_count(
        len(api_wallets),
        timeout=15000
    )


    # Act & Assert: Validate the format of each existing wallet.
    for api_wallet in api_wallets:


        currency = api_wallet["currency"]
        expected_symbol = currency_symbols[currency]


        balance_text = wallets.get_wallet_balance(currency)


        # Remove invisible bidirectional formatting characters.
        normalized = re.sub(
            r"[\u200e\u200f\u061c\u2066-\u2069]",
            "",
            balance_text
        ).strip()


        # Build the expected currency format.
        pattern = (
            rf"{re.escape(expected_symbol)}"
            rf"(?:\d{{1,3}}(?:,\d{{3}})+|\d+)"
            rf"\.\d{{2}}"
        )


        # Verify the currency symbol and numeric formatting.
        assert re.fullmatch(pattern, normalized), (
            f"Invalid balance format for {currency}: "
            f"{balance_text!r}"
        )


def test_wal_005_add_wallet_button_state(wallets_page):
    """Verify that the Add wallet button reflects available wallet currencies."""


    # Arrange
    wallets = wallets_page


    # Retrieve existing wallets for the authenticated account.
    api_wallets = get_all_wallets(
        email=USER,
        password=PASSWORD
    )


    # Identify all currencies supported by the application.
    supported_currencies = {
        currency.value for currency in CURENCY
    }


    # Identify currencies already owned by the user.
    existing_currencies = {
        wallet["currency"]
        for wallet in api_wallets
    }


    # Determine which wallets can still be added.
    available_currencies = (
        supported_currencies - existing_currencies
    )


    wallets.wait_until_loaded()


    # Wait for the wallet records to load.
    expect(
        wallets.page.get_by_text(
            "Available balance",
            exact=True
        )
    ).to_have_count(
        len(api_wallets),
        timeout=15000
    )


    # Assert: Verify the Add wallet button state.
    expect(wallets.add_wallet_button).to_be_visible()


    if available_currencies:


        # Additional wallets can still be created.
        expect(
            wallets.add_wallet_button
        ).to_be_enabled(timeout=15000)


    else:


        # All supported wallets already exist.
        expect(
            wallets.add_wallet_button
        ).to_be_disabled(timeout=15000)


def test_wal_006_add_wallet_dialog_available_currencies(
    wallet_creation_page,
    wallet_test_auth
):
    """Verify that the Add Wallet dialog offers only missing currencies."""


    # Arrange
    wallets = wallet_creation_page


    api_wallets = get_all_wallets(**wallet_test_auth)


    supported_currencies = {
        currency.value for currency in CURENCY
    }


    existing_currencies = {
        wallet["currency"]
        for wallet in api_wallets
    }


    # Calculate available currencies dynamically.
    expected_currencies = (
        supported_currencies - existing_currencies
    )


    # Ensure the account supports the test scenario.
    if not expected_currencies:
        pytest.skip("No currencies available for wallet creation")


    # Act: Open the Add Wallet dialog.
    wallets.open_add_wallet_dialog()


    # Assert: Verify the dialog components.
    expect(wallets.add_wallet_dialog_title).to_be_visible()
    expect(wallets.currency_dropdown).to_be_visible()
    expect(wallets.cancel_add_wallet_button).to_be_visible()


    # Verify that submission is disabled before selection.
    expect(
        wallets.confirm_add_wallet_button
    ).to_be_disabled()


    # Act: Open the currency dropdown.
    wallets.open_currency_dropdown()


    # Wait for all expected options.
    expect(wallets.currency_options).to_have_count(
        len(expected_currencies)
    )


    actual_currencies = (
        wallets.get_available_wallet_currencies()
    )


    # Assert: Verify available currencies and detect duplicates.
    assert Counter(actual_currencies) == Counter(
        expected_currencies
    ), (
        f"Expected {expected_currencies}, "
        f"got {actual_currencies}"
    )


    # Verify that existing currencies cannot be selected.
    assert not (
        set(actual_currencies) & existing_currencies
    ), "Existing wallet currencies are available for selection"


def test_wal_007_total_balance_accuracy(wallets_page):
    """Verify that the displayed total balance matches the backend summary."""


    # Arrange
    wallets = wallets_page


    # Retrieve the wallet summary for the authenticated account.
    api_summary = get_wallet_summary(
        email=USER,
        password=PASSWORD
    )


    # Validate the API response structure.
    assert isinstance(api_summary, list)
    assert len(api_summary) == 1, (
        f"Unexpected wallet summary: {api_summary}"
    )


    summary = api_summary[0]


    # Retrieve the preferred currency dynamically.
    preferred_currency = summary["preferred_currency"]


    # Convert the total from minor units to major units.
    expected_total = (
        Decimal(summary["total_minor"]) / Decimal("100")
    )


    wallets.wait_until_loaded()


    # Wait for all expected wallet cards.
    expect(
        wallets.page.get_by_text(
            "Available balance",
            exact=True
        )
    ).to_have_count(
        summary["wallet_count"],
        timeout=15000
    )


    # Act: Retrieve the displayed total balance.
    actual_total = wallets.get_total_balance_amount()


    # Assert: Compare the UI total against the API total.
    assert actual_total == expected_total, (
        f"Total balance mismatch in {preferred_currency}: "
        f"Expected {expected_total}, got {actual_total}"
    )


def test_wal_008_preferred_currency_accuracy(wallets_page):
    """Verify that the displayed preferred currency matches the API."""


    # Arrange
    wallets = wallets_page


    # Retrieve the wallet summary for the authenticated account.
    api_summary = get_wallet_summary(
        email=USER,
        password=PASSWORD
    )


    assert isinstance(api_summary, list)
    assert len(api_summary) == 1


    summary = api_summary[0]


    expected_currency = summary["preferred_currency"]


    wallets.wait_until_loaded()


    # Wait for all expected wallet cards.
    expect(
        wallets.page.get_by_text(
            "Available balance",
            exact=True
        )
    ).to_have_count(
        summary["wallet_count"],
        timeout=15000
    )


    # Verify that exactly one preferred label is displayed.
    preferred_label = wallets.page.get_by_text(
        "Preferred",
        exact=True
    )


    expect(preferred_label).to_have_count(
        1,
        timeout=15000
    )


    expect(preferred_label).to_be_visible()


    # Act: Retrieve the preferred currency from the UI.
    actual_currency = wallets.get_preferred_currency()


    # Assert: Compare the UI currency against the API.
    assert actual_currency == expected_currency, (
        f"Preferred currency mismatch: "
        f"Expected {expected_currency}, "
        f"got {actual_currency}"
    )


    # Verify the currency used in the total balance summary.
    expect(
        wallets.page.get_by_text(
            re.compile(
                rf"shown in\s+{re.escape(expected_currency)}\b"
            )
        )
    ).to_be_visible(timeout=15000)


def test_wal_009_cancel_wallet_creation(
    wallet_creation_page,
    wallet_test_auth
):
    """Verify that cancelling wallet creation does not modify wallet data."""


    # Arrange
    wallets = wallet_creation_page


    # Retrieve wallet records before the operation.
    api_wallets_before = get_all_wallets(
        **wallet_test_auth
    )


    existing_currencies = {
        wallet["currency"]
        for wallet in api_wallets_before
    }


    supported_currencies = {
        currency.value for currency in CURENCY
    }


    available_currencies = (
        supported_currencies - existing_currencies
    )


    # Ensure that at least one currency is available.
    if not available_currencies:
        pytest.skip("No currencies available for wallet creation")


    # Select an available currency dynamically.
    selected_currency = sorted(available_currencies)[0]


    # Store wallet identities, currencies and balances.
    expected_wallets = {
        wallet["id"]: (
            wallet["currency"],
            wallet["balance_minor"]
        )
        for wallet in api_wallets_before
    }


    # Act: Open the dialog and select a currency.
    wallets.open_add_wallet_dialog()


    wallets.select_wallet_currency(selected_currency)


    # Cancel instead of confirming wallet creation.
    wallets.cancel_wallet_creation()


    # Assert: Verify that no new wallet appears in the UI.
    expect(
        wallets.get_wallet_title(selected_currency)
    ).to_have_count(0)


    # Verify that the wallet count remains unchanged.
    expect(
        wallets.page.get_by_text(
            "Available balance",
            exact=True
        )
    ).to_have_count(len(api_wallets_before))


    # Refresh the page to verify persisted data.
    wallets.page.reload()


    wallets.wait_until_loaded()


    # Verify that the cancelled wallet was not created.
    expect(
        wallets.get_wallet_title(selected_currency)
    ).to_have_count(0)


    # Retrieve wallet records after cancellation.
    api_wallets_after = get_all_wallets(
        **wallet_test_auth
    )


    actual_wallets = {
        wallet["id"]: (
            wallet["currency"],
            wallet["balance_minor"]
        )
        for wallet in api_wallets_after
    }


    # Verify that wallet identities and balances remain unchanged.
    assert actual_wallets == expected_wallets, (
        "Wallet data changed after cancelling wallet creation"
    )


def test_wal_010_create_wallet_and_verify_persistence(
    wallet_creation_page,
    wallet_test_auth
):
    """Verify wallet creation, initial balance and backend persistence."""


    # Arrange
    wallets = wallet_creation_page


    # Retrieve existing wallet records.
    api_wallets_before = get_all_wallets(
        **wallet_test_auth
    )


    existing_currencies = {
        wallet["currency"]
        for wallet in api_wallets_before
    }


    supported_currencies = {
        currency.value for currency in CURENCY
    }


    # Identify currencies available for wallet creation.
    available_currencies = (
        supported_currencies - existing_currencies
    )


    if not available_currencies:
        pytest.skip("No currencies available for wallet creation")


    # Select an available currency dynamically.
    selected_currency = sorted(available_currencies)[0]


    # Verify that the selected wallet does not exist.
    expect(
        wallets.get_wallet_title(selected_currency)
    ).to_have_count(0)


    # Act: Create a new wallet through the UI.
    wallets.open_add_wallet_dialog()


    wallets.select_wallet_currency(selected_currency)


    wallets.confirm_wallet_creation()


    # Assert: Verify that the new wallet appears.
    expect(
        wallets.get_wallet_title(selected_currency)
    ).to_be_visible(timeout=15000)


    # Verify the initial wallet balance.
    assert wallets.get_wallet_balance_amount(
        selected_currency
    ) == Decimal("0.00"), (
        "New wallet must have a zero initial balance"
    )


    # Retrieve updated wallet records from the backend.
    api_wallets_after = get_all_wallets(
        **wallet_test_auth
    )


    # Verify that exactly one wallet was added.
    assert len(api_wallets_after) == len(
        api_wallets_before
    ) + 1, "Unexpected wallet count after creation"


    # Locate the newly created wallet in the API response.
    new_wallets = [
        wallet
        for wallet in api_wallets_after
        if wallet["currency"] == selected_currency
    ]


    assert len(new_wallets) == 1, (
        f"Expected exactly one new {selected_currency} wallet"
    )


    new_wallet = new_wallets[0]


    # Verify the initial balance in the backend.
    assert new_wallet["balance_minor"] == 0, (
        "New wallet has an incorrect initial balance"
    )


    # Verify that existing wallet records remain unchanged.
    expected_existing_wallets = {
        wallet["id"]: (
            wallet["currency"],
            wallet["balance_minor"]
        )
        for wallet in api_wallets_before
    }


    actual_existing_wallets = {
        wallet["id"]: (
            wallet["currency"],
            wallet["balance_minor"]
        )
        for wallet in api_wallets_after
        if wallet["id"] != new_wallet["id"]
    }


    assert actual_existing_wallets == expected_existing_wallets, (
        "Existing wallet data changed during wallet creation"
    )


    # Refresh the page to verify persistence.
    wallets.page.reload()


    wallets.wait_until_loaded()


    # Verify that the new wallet remains visible.
    expect(
        wallets.get_wallet_title(selected_currency)
    ).to_be_visible(timeout=15000)


    # Verify that the balance remains zero after refresh.
    assert wallets.get_wallet_balance_amount(
        selected_currency
    ) == Decimal("0.00")


    # Verify the updated wallet count in the UI.
    expect(
        wallets.page.get_by_text(
            "Available balance",
            exact=True
        )
    ).to_have_count(len(api_wallets_after))
