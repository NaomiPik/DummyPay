import pytest
import re
from config import USER, PASSWORD
from itertools import permutations
from utilities.consts import CURENCY
from playwright.sync_api import expect
from decimal import Decimal, ROUND_HALF_UP
from utilities.backend.wallets_api import get_wallet_summary
from utilities.backend.conversion_api import get_exchange_rate
from utilities.backend.conversion_api import preview_conversion
from utilities.backend.conversion_api import get_exchange_rates
CURRENCIES = [currency.value for currency in CURENCY]




@pytest.mark.parametrize(
    "source,target",
    list(permutations(CURRENCIES, 2))
)
def test_con_001_conversion_accuracy(conversion, source, target):
    """
    CON-001: Verify conversion amounts and exchange rates
    against the backend for all different currency pairs.
    """


    # Arrange: Retrieve the expected conversion from the API.
    amount = "100"


    api_result = preview_conversion(
        10000, source, target,
        email=USER,
        password=PASSWORD
    )


    expected_amount = Decimal(
        api_result["receiving_amount_minor"]
    ) / 100


    expected_rate = Decimal(
        str(api_result["rate"])
    ).quantize(
        Decimal("0.000001"),
        rounding=ROUND_HALF_UP
    )


    # Act: Perform the conversion through the UI.
    conversion.set_conversion(amount, source, target)


    # Assert: Verify the selected currencies and amount.
    assert conversion.get_from_currency() == source
    assert conversion.get_to_currency() == target
    assert conversion.get_amount_value() == amount


    # Verify the conversion result and exchange rate.
    conversion.expect_converted_amount(expected_amount)
    assert conversion.get_displayed_rate() == expected_rate


@pytest.mark.parametrize("currency", CURRENCIES)
def test_con_002_same_currency_conversion(conversion, currency):
    """
    CON-002: Verify that converting a currency to itself
    preserves the amount and uses an exchange rate of 1.
    """


    # Arrange: Define the conversion amount.
    amount = "150.75"


    # Act: Convert the currency to itself.
    conversion.set_conversion(amount, currency, currency)


    # Assert: Verify the selected currencies.
    assert conversion.get_from_currency() == currency
    assert conversion.get_to_currency() == currency


    # Verify that the entered amount remains unchanged.
    assert conversion.get_amount_value() == amount


    # Verify the exchange rate and conversion result.
    expect(
        conversion.section.get_by_text(
            re.compile(
                rf"Rate:\s*1\s+{currency}\s*=\s*1(\.0+)?\s+{currency}\b"
            )
        )
    ).to_be_visible(timeout=15000)
    assert conversion.get_displayed_rate() == Decimal("1")
    conversion.expect_converted_amount(Decimal(amount))


def test_con_003_swap_currencies(conversion):
    """
    CON-003: Verify that swapping currencies preserves
    the entered amount and updates the conversion correctly.
    """


    # Arrange: Set the initial conversion.
    amount = "100"
    source = "ILS"
    target = "USD"


    conversion.set_conversion(amount, source, target)


    # Retrieve the expected result for the reversed pair.
    api_result = preview_conversion(
        10000, target, source,
        email=USER,
        password=PASSWORD
    )


    expected_amount = Decimal(
        api_result["receiving_amount_minor"]
    ) / 100


    expected_rate = Decimal(
        str(api_result["rate"])
    ).quantize(
        Decimal("0.000001"),
        rounding=ROUND_HALF_UP
    )


    # Act: Swap the currencies.
    conversion.swap_currencies()


    # Assert: Verify the reversed currency selection.
    assert conversion.get_from_currency() == target
    assert conversion.get_to_currency() == source


    # Verify that the entered amount is preserved.
    assert conversion.get_amount_value() == amount


    # Verify the updated conversion against the API.
    conversion.expect_converted_amount(expected_amount)
    assert conversion.get_displayed_rate() == expected_rate


def test_con_004_dynamic_amount_update(conversion):
    """
    CON-004: Verify that changing the amount dynamically
    updates the conversion result according to the API.
    """


    # Arrange: Read the currently selected currencies.
    source = conversion.get_from_currency()
    target = conversion.get_to_currency()


    # Ensure that two different currencies are selected.
    if source == target:
        target = next(c for c in CURRENCIES if c != source)


    # Set the initial conversion.
    conversion.set_conversion("100", source, target)


    # Test multiple amounts without changing currencies.
    for amount in ["100", "250.75", "50.25"]:


        # Retrieve the expected result from the API.
        api_result = preview_conversion(
            int(Decimal(amount) * 100),
            source,
            target,
            email=USER,
            password=PASSWORD
        )


        expected_amount = Decimal(
            api_result["receiving_amount_minor"]
        ) / 100


        # Act: Update only the amount.
        conversion.set_amount(amount)


        # Assert: Verify that currencies remain unchanged.
        assert conversion.get_from_currency() == source
        assert conversion.get_to_currency() == target
        assert conversion.get_amount_value() == amount


        # Verify the updated conversion result.
        conversion.expect_converted_amount(expected_amount)




def test_con_005_large_amount_conversion(conversion):
    """
    CON-005: Verify accurate conversion of a large amount
    against the backend without losing decimal precision.
    """


    # Arrange: Define a large conversion amount.
    amount = "999999.99"


    # Select currencies dynamically.
    source = conversion.get_from_currency()
    target = conversion.get_to_currency()


    if source == target:
        target = next(c for c in CURRENCIES if c != source)


    # Retrieve the expected conversion from the API.
    api_result = preview_conversion(
        int(Decimal(amount) * 100),
        source,
        target,
        email=USER,
        password=PASSWORD
    )


    expected_amount = Decimal(
        api_result["receiving_amount_minor"]
    ) / 100


    # Act: Perform the conversion.
    conversion.set_conversion(amount, source, target)


    # Assert: Verify the selected currencies and amount.
    assert conversion.get_from_currency() == source
    assert conversion.get_to_currency() == target
    assert conversion.get_amount_value() == amount


    # Verify the exact conversion result against the API.
    conversion.expect_converted_amount(expected_amount)


def test_con_006_exchange_rates_accuracy(wallets_page):
    """
    CON-006: Verify that displayed exchange rates match
    the backend rates for the user's preferred currency.
    """


    # Arrange: Retrieve the wallet summary from the API.
    summary = get_wallet_summary(
        email=USER,
        password=PASSWORD
    )


    # Identify the preferred currency dynamically.
    assert summary, "Wallet summary is empty"


    source = summary[0]["preferred_currency"]


    assert source in CURRENCIES, (
        f"Unsupported preferred currency: {source}"
    )


    # Identify all supported target currencies.
    targets = [c for c in CURRENCIES if c != source]


    for target in targets:


        # Retrieve the expected exchange rate from the API.
        expected_rate = get_exchange_rate(
            source,
            target,
            email=USER,
            password=PASSWORD
        ).quantize(
            Decimal("0.000001"),
            rounding=ROUND_HALF_UP
        )


        # Read the displayed exchange rate.
        actual_rate = wallets_page.get_exchange_rate(
            currency=target,
            from_currency=source
        )


        # Assert: Compare the UI rate against the API.
        assert actual_rate == expected_rate, (
            f"Rate mismatch for {source} -> {target}: "
            f"Expected {expected_rate}, got {actual_rate}"
        )




     # Negative Testing


def test_con_007_amount_too_small(conversion):
    """
    CON-007: Verify that the application rejects an amount
    that is too small to produce a valid conversion result.
    """


    # Arrange: Retrieve current exchange rates from the API.
    rates = get_exchange_rates(
        email=USER,
        password=PASSWORD
    )


    # Find a currency pair that rounds 0.01 to zero.
    pair = next(
        (
            rate for rate in rates
            if rate["from_currency"] != rate["to_currency"]
            and Decimal("0") < Decimal(str(rate["rate"])) < Decimal("0.5")
        ),
        None
    )


    if pair is None:
        pytest.skip("No suitable exchange rate for this scenario")


    source = pair["from_currency"]
    target = pair["to_currency"]


    # Act: Enter the minimum positive amount.
    conversion.set_conversion("0.01", source, target)


    # Assert: Verify the validation message.
    expect(
        conversion.get_validation_message(
            "Amount is too small to convert."
        )
    ).to_be_visible(timeout=15000)


@pytest.mark.parametrize("amount", ["0.001", "10.123", "100.9999"])
def test_con_008_decimal_precision_validation(conversion, amount):
    """
    CON-008: Verify that amounts with more than two
    decimal places are rejected by the application.
    """


    # Arrange: Read the currently selected currencies.
    source = conversion.get_from_currency()
    target = conversion.get_to_currency()


    if source == target:
        target = next(c for c in CURRENCIES if c != source)


    # Act: Enter an amount with invalid decimal precision.
    conversion.set_conversion(amount, source, target)


    # Assert: Verify the validation message.
    expect(
        conversion.get_validation_message(
            "Use at most 2 decimal places."
        )
    ).to_be_visible(timeout=15000)


@pytest.mark.parametrize("amount", ["abc", "12abc", "@#$", ""])
def test_con_009_invalid_amount_validation(conversion, amount):
    """
    CON-009: Verify that invalid and empty amounts
    do not produce a valid conversion result.
    """


    # Arrange: Select currencies dynamically.
    source = conversion.get_from_currency()
    target = conversion.get_to_currency()


    if source == target:
        target = next(c for c in CURRENCIES if c != source)


    # Initialize a valid conversion.
    conversion.set_conversion("100", source, target)


    # Act: Enter an invalid or empty amount.
    conversion.set_amount(amount)


    # Assert: Verify that the entered value is preserved.
    expect(conversion.amount_input).to_have_value(amount)


    # Verify that no conversion result is displayed.
    expect(conversion.converted_amount).to_have_text(
        "—",
        timeout=15000
    )


    # Non-empty invalid amounts must display an error.
    if amount != "":
        expect(
            conversion.get_validation_message(
                "Enter a valid positive number."
            )
        ).to_be_visible(timeout=15000)


@pytest.mark.parametrize("amount,expected_message", [
    ("0", "Amount must be greater than zero."),
    ("0.00", "Amount must be greater than zero."),
    ("-0.01", "Enter a valid positive number."),
    ("-100", "Enter a valid positive number.")
])
def test_con_010_non_positive_amount_validation(
    conversion, amount, expected_message
):
    """
    CON-010: Verify that zero and negative amounts
    are rejected with the appropriate validation message.
    """


    # Arrange: Select currencies dynamically.
    source = conversion.get_from_currency()
    target = conversion.get_to_currency()


    if source == target:
        target = next(c for c in CURRENCIES if c != source)


    # Initialize a valid conversion.
    conversion.set_conversion("100", source, target)


    # Act: Enter a zero or negative amount.
    conversion.set_amount(amount)


    # Assert: Verify the entered value.
    expect(conversion.amount_input).to_have_value(amount)


    # Verify that no conversion result is displayed.
    expect(conversion.converted_amount).to_have_text(
        "—",
        timeout=15000
    )


    # Verify the expected validation message.
    expect(
        conversion.get_validation_message(expected_message)
    ).to_be_visible(timeout=15000)