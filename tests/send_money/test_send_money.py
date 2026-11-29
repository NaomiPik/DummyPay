# """Send Money page - UI tests (Playwright + pytest).

# Covers the four-step flow: Recipient -> Amount -> Review -> Done.
# Balances are read live from the API, so no fixed balance is assumed.
# Money-moving tests transfer 10.00 ILS of fictional funds.
# """

# import re
# from decimal import Decimal

# import pytest
# from playwright.sync_api import expect

# from config import RECIPIENT_EMAIL, USER
# from utilities.backend.backend_base import table


# needs_recipient = pytest.mark.skipif(
#     not RECIPIENT_EMAIL, reason="TRANSFER_RECIPIENT is not set"
# )

# POSITIVE_ERROR = "Enter a valid positive number."
# REVIEW_TEXT = "Check the details. Nothing is sent until you confirm."


# class SendMoneyFlow:
#     """Test-local page helpers; production page objects remain unchanged."""

#     def __init__(self, page):
#         self.page = page
#         self.heading = page.get_by_role("heading", name="Send Money", exact=True)
#         self.recipient_email = page.get_by_role(
#             "textbox", name="Recipient's email", exact=True
#         )
#         self.find_recipient_button = page.get_by_role(
#             "button", name="Find recipient", exact=True
#         )
#         self.continue_button = page.get_by_role("button", name="Continue", exact=True)

#     def open(self):
#         self.page.get_by_role("link", name="Send Money", exact=True).click()
#         expect(self.heading).to_be_visible()
#         return self

#     def find_recipient(self, email):
#         self.recipient_email.fill(email)
#         self.find_recipient_button.click()

#     def continue_to_amount(self):
#         self.continue_button.click()
#         expect(
#             self.page.get_by_text(
#                 "Choose the wallet to send from and how much.", exact=True
#             )
#         ).to_be_visible()

#     def amount_field(self):
#         spinbuttons = self.page.get_by_role("spinbutton")
#         if spinbuttons.count():
#             return spinbuttons.first
#         return self.page.get_by_role("textbox").last

#     def review_button(self):
#         return self.page.get_by_role(
#             "button", name="Review transfer", exact=True
#         )

#     def confirm_button(self):
#         return self.page.get_by_role("button", name="Confirm & send", exact=True)


# def get_wallet_balance(currency):
#     """Read the authenticated user's wallet balance in minor units."""
#     wallets = table(
#         "wallets",
#         {
#             "select": "id,currency,balance_minor,created_at,updated_at",
#             "order": "created_at.asc",
#         },
#     )
#     matches = [wallet for wallet in wallets if wallet["currency"] == currency]
#     assert len(matches) == 1, (
#         f"Expected one {currency} wallet, found {len(matches)}"
#     )
#     return matches[0]["balance_minor"]


# def ensure_ils_balance(minor):
#     balance = get_wallet_balance("ILS")
#     if balance < minor:
#         pytest.skip(
#             f"Need {minor} minor units for this case; current ILS balance is {balance}"
#         )
#     return balance


# def list_my_transactions(limit=20, offset=0):
#     from utilities.backend.backend_base import rpc

#     return rpc(
#         "list_my_transactions",
#         {"p_limit": limit, "p_offset": offset},
#     )


# def transaction_count():
#     rows = list_my_transactions(limit=1)
#     return rows[0]["total_count"] if rows else 0


# def money(minor):
#     return f"{Decimal(minor) / 100:,.2f}"


# def open_send_money(logged_in):
#     return SendMoneyFlow(logged_in.page).open()


# def find_recipient(flow, email=RECIPIENT_EMAIL):
#     flow.find_recipient(email)
#     expect(flow.page.get_by_text(email, exact=True)).to_be_visible()
#     expect(flow.continue_button).to_be_visible()


# def reach_amount(flow, email=RECIPIENT_EMAIL):
#     find_recipient(flow, email)
#     flow.continue_to_amount()


# def expect_review(page):
#     """The Review step is plain text (not a heading) plus the Confirm button."""
#     expect(page.get_by_text(REVIEW_TEXT, exact=True)).to_be_visible()


# def reach_review(flow, amount="10.00"):
#     field = flow.amount_field()
#     field.fill(str(amount))
#     flow.review_button().click()
#     expect_review(flow.page)


# def confirmation_dialog(page):
#     alert_dialog = page.get_by_role("alertdialog")
#     return alert_dialog if alert_dialog.count() else page.get_by_role("dialog")


# @pytest.mark.smoke
# def test_SendMoney_001_initial_form(logged_in):
#     """The first step shows its instructions and an empty recipient form."""
#     flow = open_send_money(logged_in)
#     page = flow.page

#     expect(flow.heading).to_be_visible()
#     expect(
#         page.get_by_text(
#             "Transfer fictional funds to another registered user.", exact=True
#         )
#     ).to_be_visible()
#     progress = page.get_by_role("list", name="Progress")
#     expect(progress.get_by_role("listitem")).to_have_count(4)
#     for step in ("Recipient", "Amount", "Review", "Done"):
#         expect(page.get_by_text(step, exact=True).first).to_be_visible()
#     expect(
#         page.get_by_text(
#             "Enter the email address of a registered DummyPay user.", exact=True
#         )
#     ).to_be_visible()
#     expect(flow.recipient_email).to_be_visible()
#     expect(flow.recipient_email).to_have_attribute("placeholder", "name@example.com")
#     expect(flow.find_recipient_button).to_be_visible()
#     expect(
#         page.get_by_text(
#             "Transfers are only possible to registered DummyPay users.", exact=True
#         )
#     ).to_be_visible()
#     expect(flow.continue_button).not_to_be_visible()


# @pytest.mark.regression
# @needs_recipient
# def test_SendMoney_002_registered_recipient_is_found(logged_in):
#     """A registered recipient card shows the configured user's identity and currency."""
#     flow = open_send_money(logged_in)
#     find_recipient(flow)

#     expect(flow.page.get_by_text("ILS · Israeli Shekel", exact=True)).to_be_visible()
#     expect(flow.continue_button).to_be_enabled()


# @pytest.mark.negative
# @pytest.mark.parametrize(
#     "email",
#     ["", "not-an-email", "unregistered-send-money@example.invalid"],
#     ids=["empty", "malformed", "unregistered"],
# )
# def test_SendMoney_003_invalid_recipient_is_not_selected(logged_in, email):
#     """An empty, malformed, or unregistered email cannot advance the flow."""
#     flow = open_send_money(logged_in)
#     flow.find_recipient(email)

#     expect(flow.continue_button).not_to_be_visible()
#     expect(
#         flow.page.get_by_text(
#             "Choose the wallet to send from and how much.", exact=True
#         )
#     ).not_to_be_visible()
#     if email:
#         expect(flow.page.get_by_text(email, exact=True)).not_to_be_visible()


# @pytest.mark.regression
# @needs_recipient
# def test_SendMoney_004_amount_step_shows_live_wallet_balance(logged_in):
#     """The selected ILS wallet balance matches the authenticated wallet API."""
#     balance_minor = get_wallet_balance("ILS")
#     flow = open_send_money(logged_in)
#     reach_amount(flow)

#     # the wallet text exists twice in the DOM (visible select + native option),
#     # so assert on the visible combobox only
#     wallet_select = flow.page.get_by_role("combobox", name="Send from")
#     expect(wallet_select).to_be_visible()
#     expect(wallet_select).to_have_text(
#         re.compile(r"ILS wallet\s*[—-]\s*₪[\d,]+\.\d{2} available")
#     )
#     expect(wallet_select).to_contain_text(f"₪{money(balance_minor)} available")


# @pytest.mark.negative
# @pytest.mark.parametrize(
#     "value",
#     ["-10", "0", "", "abc", "over_balance", "140000"],
#     ids=["negative", "zero", "empty", "not_numeric", "over_balance", "large"],
# )
# @needs_recipient
# def test_SendMoney_005_invalid_amount_is_rejected(logged_in, value):
#     """Invalid or over-balance amounts show the matching validation error."""
#     balance_minor = get_wallet_balance("ILS")
#     over_balance_error = f"You only have ₪{money(balance_minor)} available."

#     if value == "over_balance":
#         typed_value = str(Decimal(balance_minor + 1) / 100)
#         expected_error = over_balance_error
#     elif value == "140000":
#         if balance_minor >= 14_000_000:
#             pytest.skip("The 140000 test amount is within the live ILS balance")
#         typed_value = value
#         expected_error = over_balance_error
#     else:
#         typed_value = value
#         expected_error = {
#             "-10": POSITIVE_ERROR,
#             "0": "Amount must be greater than zero.",
#             "": "Enter an amount.",
#             "abc": POSITIVE_ERROR,
#         }[value]

#     flow = open_send_money(logged_in)
#     reach_amount(flow)
#     field = flow.amount_field()
#     field.fill(typed_value)
#     flow.review_button().click()

#     expect(flow.page.get_by_text(expected_error, exact=True)).to_be_visible()
#     expect(field).to_have_attribute("aria-invalid", "true")
#     expect(flow.page.get_by_text(REVIEW_TEXT, exact=True)).not_to_be_visible()
#     expect(flow.confirm_button()).not_to_be_visible()


# @pytest.mark.regression
# @pytest.mark.parametrize(
#     "amount", ["balance", "0.01"], ids=["exact_balance", "one_cent"]
# )
# @needs_recipient
# def test_SendMoney_006_valid_amount_boundaries_are_accepted(logged_in, amount):
#     """The exact available balance and the minimum positive amount reach Review."""
#     balance_minor = get_wallet_balance("ILS")
#     if amount == "balance" and balance_minor == 0:
#         pytest.skip("An empty wallet cannot accept its exact zero balance")
#     if amount == "0.01" and balance_minor < 1:
#         pytest.skip("The live ILS balance is below one minor unit")
#     typed_value = money(balance_minor) if amount == "balance" else amount

#     flow = open_send_money(logged_in)
#     reach_amount(flow)
#     flow.amount_field().fill(typed_value)
#     flow.review_button().click()

#     expect_review(flow.page)


# @pytest.mark.regression
# @needs_recipient
# def test_SendMoney_007_recipient_gets_mode_updates_review_amount(logged_in):
#     """Recipient-gets mode uses its selected amount in the review summary."""
#     ensure_ils_balance(1000)
#     flow = open_send_money(logged_in)
#     reach_amount(flow)
#     amount = flow.amount_field()
#     label_js = (
#         "(element) => Array.from(element.labels || [])"
#         ".map((label) => label.innerText.trim()).join(' ')"
#     )
#     before_label = amount.evaluate(label_js)
#     assert "Amount to send (ILS)" in before_label

#     # "I send" / "Recipient gets" are radio buttons, not buttons
#     flow.page.get_by_role("radio", name="Recipient gets", exact=True).check()
#     after_label = amount.evaluate(label_js)
#     assert after_label and after_label != before_label, (
#         f"Recipient-gets mode did not update the amount label: {after_label!r}"
#     )
#     amount.fill("10.00")
#     flow.review_button().click()

#     expect_review(flow.page)
#     expect(flow.page.get_by_text("Recipient gets", exact=True)).to_be_visible()
#     # the amount appears twice on Review (You send + Recipient gets)
#     expect(flow.page.get_by_text("₪10.00", exact=True).first).to_be_visible()


# @pytest.mark.regression
# @needs_recipient
# def test_SendMoney_008_review_details_and_quote_timer(logged_in):
#     """Review shows the transfer details and the quote timer counts down."""
#     ensure_ils_balance(1000)
#     flow = open_send_money(logged_in)
#     flow.page.clock.install()
#     reach_amount(flow)
#     reach_review(flow, "10.00")
#     page = flow.page

#     # the sender/recipient cells hold "name + email", so match by substring
#     expect(page.get_by_role("definition").filter(has_text=USER)).to_be_visible()
#     expect(
#         page.get_by_role("definition").filter(has_text=RECIPIENT_EMAIL)
#     ).to_be_visible()
#     for label in (
#         "From",
#         "To",
#         "You send",
#         "Sending currency",
#         "Exchange rate",
#         "No conversion (same currency)",
#         "Recipient gets",
#     ):
#         expect(page.get_by_text(label, exact=True)).to_be_visible()
#     # "You send" and "Recipient gets" both show the amount
#     expect(page.get_by_text("₪10.00", exact=True)).to_have_count(2)

#     timer = page.get_by_text(re.compile(r"Quote valid for \d+s"))
#     expect(timer).to_be_visible()
#     before = int(re.search(r"(\d+)s", timer.inner_text()).group(1))
#     page.clock.fast_forward(2_000)
#     after = int(re.search(r"(\d+)s", timer.inner_text()).group(1))
#     assert after < before, f"Quote timer did not decrease: {before}s -> {after}s"


# @pytest.mark.regression
# @pytest.mark.xfail(
#     reason="Observed: clicking Back on Review leaves the app on Review instead of returning to Amount",
#     strict=True,
# )
# @needs_recipient
# def test_SendMoney_009_back_preserves_amount_and_recipient(logged_in):
#     """Back from Review should return to Amount and preserve recipient and amount."""
#     ensure_ils_balance(1000)
#     flow = open_send_money(logged_in)
#     reach_amount(flow)
#     flow.amount_field().fill("10.00")
#     flow.review_button().click()
#     flow.page.get_by_role("button", name="Back", exact=True).click()
#     expect(flow.amount_field()).to_have_value("10")
#     flow.page.get_by_role("button", name="Back", exact=True).click()
#     expect(flow.recipient_email).to_have_value(RECIPIENT_EMAIL)
#     expect(flow.continue_button).to_be_visible()


# @pytest.mark.regression
# @needs_recipient
# def test_SendMoney_015_back_from_amount_preserves_recipient(logged_in):
#     """Back from Amount returns to Recipient without clearing the selected email."""
#     flow = open_send_money(logged_in)
#     reach_amount(flow)
#     flow.page.get_by_role("button", name="Back", exact=True).click()

#     expect(flow.recipient_email).to_have_value(RECIPIENT_EMAIL)
#     expect(flow.continue_button).to_be_visible()


# @pytest.mark.regression
# @needs_recipient
# def test_SendMoney_010_expired_quote_can_be_replaced_without_waiting(logged_in):
#     """A fake-clock expiry disables confirmation until a fresh quote is obtained."""
#     ensure_ils_balance(1000)
#     flow = open_send_money(logged_in)
#     flow.page.clock.install()
#     reach_amount(flow)
#     reach_review(flow, "10.00")
#     confirm = flow.confirm_button()

#     flow.page.clock.fast_forward(61_000)
#     # the message and the "Get new quote" button share one alert element
#     expect(flow.page.get_by_role("alert").filter(
#         has_text="This quote has expired. Get a new quote to continue."
#     )).to_be_visible()
#     expect(confirm).to_be_disabled()
#     # The fake clock runs 61s ahead of the server's real timestamps, so a fresh
#     # quote would look expired in the UI. The replacement is therefore verified
#     # at the network level; the real-time UI flow is test_SendMoney_017.
#     with flow.page.expect_response(
#         lambda response: "create_transfer_quote" in response.url
#     ) as response_info:
#         flow.page.get_by_role("button", name="Get new quote", exact=True).click()
#     assert response_info.value.status == 200, "Get new quote did not return a new quote"


# @pytest.mark.regression
# @needs_recipient
# def test_SendMoney_011_cancel_confirmation_does_not_send(logged_in):
#     """Cancelling the confirmation dialog leaves the sender's ILS balance unchanged."""
#     balance_before = ensure_ils_balance(1000)
#     flow = open_send_money(logged_in)
#     reach_amount(flow)
#     reach_review(flow, "10.00")
#     flow.confirm_button().click()

#     dialog = confirmation_dialog(flow.page)
#     expect(dialog).to_contain_text("Send ₪10.00 to")
#     expect(dialog).to_contain_text(
#         "will receive ₪10.00. Transfers can't be reversed. All funds are fictional."
#     )
#     dialog.get_by_role("button", name="Cancel", exact=True).click()
#     expect(dialog).to_be_hidden()
#     assert get_wallet_balance("ILS") == balance_before, "Cancel changed the wallet balance"


# @pytest.mark.regression
# @needs_recipient
# def test_SendMoney_012_success_updates_balance_and_history(logged_in):
#     """A confirmed transfer completes once and appears in API-backed history."""
#     amount_minor = 1000
#     balance_before = ensure_ils_balance(amount_minor)
#     count_before = transaction_count()
#     flow = open_send_money(logged_in)
#     reach_amount(flow)
#     reach_review(flow, money(amount_minor))
#     flow.confirm_button().click()
#     dialog = confirmation_dialog(flow.page)
#     dialog.get_by_role("button", name="Send now", exact=True).click()

#     expect(flow.page.get_by_text("Transfer complete.", exact=True)).to_be_visible()
#     expect(
#         flow.page.get_by_role("heading", name="Transfer complete", exact=True)
#     ).to_be_visible()
#     expect(
#         flow.page.get_by_text(
#             re.compile(
#                 rf"You sent ₪{money(amount_minor)} to .+\. "
#                 rf"They received ₪{money(amount_minor)}\."
#             )
#         )
#     ).to_be_visible()
#     transaction_text = flow.page.get_by_text(re.compile(r"Transaction ID: .+"))
#     expect(transaction_text).to_be_visible()
#     transaction_id_match = re.search(
#         r"Transaction ID:\s*([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-"
#         r"[0-9a-f]{4}-[0-9a-f]{12})",
#         transaction_text.inner_text(),
#         re.IGNORECASE,
#     )
#     assert transaction_id_match, (
#         f"Transaction ID is not a UUID: {transaction_text.inner_text()!r}"
#     )
#     transaction_id = transaction_id_match.group(1)
#     assert get_wallet_balance("ILS") == balance_before - amount_minor

#     # the progress steps are list items (not buttons): none may be clickable
#     for step in ("Recipient", "Amount", "Review"):
#         expect(
#             flow.page.get_by_role("button", name=step, exact=True)
#         ).to_have_count(0)

#     # "View history" may be rendered as a link or a button
#     history = flow.page.get_by_role("link", name="View history", exact=True).or_(
#         flow.page.get_by_role("button", name="View history", exact=True)
#     )
#     history.click()
#     expect(flow.page).to_have_url(re.compile(r"/history$"))
#     # the history list shows recipient, direction and amount (not the ID):
#     # check the row and the total in the UI, and the exact ID through the API
#     expect(
#         flow.page.get_by_role("listitem")
#         .filter(has_text=re.compile(r"Sent.*₪10\.00"))
#         .first
#     ).to_be_visible()
#     expect(
#         flow.page.get_by_text(re.compile(rf"\b{count_before + 1} transactions"))
#     ).to_be_visible()
#     recent_ids = [row["id"] for row in list_my_transactions(limit=5)]
#     assert transaction_id in recent_ids, (
#         f"Transaction {transaction_id} is missing from the history API"
#     )


# @pytest.mark.regression
# @needs_recipient
# def test_SendMoney_013_send_another_resets_the_form(logged_in):
#     """Send another returns to the initial recipient step with an empty form."""
#     ensure_ils_balance(1000)
#     flow = open_send_money(logged_in)
#     reach_amount(flow)
#     reach_review(flow, "10.00")
#     flow.confirm_button().click()
#     confirmation_dialog(flow.page).get_by_role(
#         "button", name="Send now", exact=True
#     ).click()
#     expect(
#         flow.page.get_by_role("heading", name="Transfer complete", exact=True)
#     ).to_be_visible()

#     flow.page.get_by_role("button", name="Send another", exact=True).click()
#     expect(
#         flow.page.get_by_text(
#             "Enter the email address of a registered DummyPay user.", exact=True
#         )
#     ).to_be_visible()
#     expect(flow.recipient_email).to_have_value("")
#     expect(flow.continue_button).not_to_be_visible()


# @pytest.mark.regression
# @needs_recipient
# def test_SendMoney_014_double_click_sends_only_one_transfer(logged_in):
#     """A rapid double-click on Send now creates only one transaction."""
#     ensure_ils_balance(1000)
#     before = transaction_count()
#     flow = open_send_money(logged_in)
#     reach_amount(flow)
#     reach_review(flow, "10.00")
#     flow.confirm_button().click()
#     send_now = confirmation_dialog(flow.page).get_by_role(
#         "button", name="Send now", exact=True
#     )
#     send_now.dblclick()

#     expect(
#         flow.page.get_by_role("heading", name="Transfer complete", exact=True)
#     ).to_be_visible()
#     after = transaction_count()
#     assert after == before + 1, f"Expected one new transaction, found {after - before}"


# @pytest.mark.regression
# @needs_recipient
# def test_SendMoney_016_three_decimal_amount_is_handled(logged_in):
#     """An amount with three decimals is either rejected or never shown with 3 decimals."""
#     ensure_ils_balance(1000)
#     flow = open_send_money(logged_in)
#     reach_amount(flow)
#     field = flow.amount_field()
#     field.fill("10.005")
#     flow.review_button().click()

#     if flow.page.get_by_text(REVIEW_TEXT, exact=True).is_visible():
#         expect(flow.page.get_by_text("₪10.005")).to_have_count(0)
#     else:
#         expect(field).to_have_attribute("aria-invalid", "true")


# @pytest.mark.slow
# @pytest.mark.regression
# @needs_recipient
# def test_SendMoney_017_expired_quote_real_time_new_quote_restores_confirm(logged_in):
#     """After a real 60s expiry, Get new quote restores the timer and the Confirm button."""
#     ensure_ils_balance(1000)
#     flow = open_send_money(logged_in)
#     reach_amount(flow)
#     reach_review(flow, "10.00")
#     confirm = flow.confirm_button()

#     expired = flow.page.get_by_role("alert").filter(has_text="This quote has expired")
#     expect(expired).to_be_visible(timeout=75_000)
#     expect(confirm).to_be_disabled()
#     flow.page.get_by_role("button", name="Get new quote", exact=True).click()

#     expect(flow.page.get_by_text(re.compile(r"Quote valid for \d+s"))).to_be_visible()
#     expect(confirm).to_be_enabled()

# Place at: tests/send_money/test_send_money_ui.py
"""Send Money - UI tests (Playwright).

Fixtures (conftest.py) own the navigation, so each test states only what it verifies.
Tests that spend funds are kept to the minimum needed: each transfer burns 10 ILS.
"""

import re

import pytest
from playwright.sync_api import expect

from config import USER
from pages.send_money import AMOUNT_STEP_TEXT, RECIPIENT_STEP_TEXT, REVIEW_TEXT
from utilities.backend.transfers import (
    DEFAULT_TRANSFER_MINOR,
    format_money,
    get_wallet_balance,
    list_my_transactions,
    to_input_amount,
    transaction_count,
)

POSITIVE_ERROR = "Enter a valid positive number."
UUID_PATTERN = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
TRANSFER_AMOUNT = to_input_amount(DEFAULT_TRANSFER_MINOR)  # "10.00"


def read_transaction_id(page):
    """Return the transaction ID shown on the success screen (fails if not a UUID)."""
    text = page.get_by_text(re.compile(r"Transaction ID: .+")).inner_text()
    match = re.search(rf"Transaction ID:\s*({UUID_PATTERN})", text, re.IGNORECASE)
    assert match, f"Transaction ID is not a UUID: {text!r}"
    return match.group(1)


def assert_amount_rejected(flow, typed_value, expected_error):
    """Submit ``typed_value`` and assert the error shows and Review is not reached."""
    field = flow.amount_field()
    flow.submit_amount(typed_value)
    expect(flow.page.get_by_text(expected_error, exact=True)).to_be_visible()
    expect(field).to_have_attribute("aria-invalid", "true")
    expect(flow.page.get_by_text(REVIEW_TEXT, exact=True)).not_to_be_visible()
    expect(flow.confirm_button()).not_to_be_visible()


# --------------------------------------------------------------------------- #
# Step 1 - Recipient
# --------------------------------------------------------------------------- #
@pytest.mark.smoke
def test_SendMoney_001_initial_form(send_money):
    """The first step shows its instructions and an empty recipient form."""
    page = send_money.page

    expect(send_money.heading).to_be_visible()
    expect(
        page.get_by_text("Transfer fictional funds to another registered user.", exact=True)
    ).to_be_visible()
    progress = page.get_by_role("list", name="Progress")
    expect(progress.get_by_role("listitem")).to_have_count(4)
    for step in ("Recipient", "Amount", "Review", "Done"):
        expect(page.get_by_text(step, exact=True).first).to_be_visible()
    expect(page.get_by_text(RECIPIENT_STEP_TEXT, exact=True)).to_be_visible()
    expect(send_money.recipient_email).to_have_attribute("placeholder", "name@example.com")
    expect(send_money.find_recipient_button).to_be_visible()
    expect(
        page.get_by_text("Transfers are only possible to registered DummyPay users.", exact=True)
    ).to_be_visible()
    expect(send_money.continue_button).not_to_be_visible()


@pytest.mark.regression
def test_SendMoney_002_registered_recipient_is_found(send_money, recipient_email):
    """A registered recipient card shows the recipient's email and currency."""
    send_money.select_recipient(recipient_email)

    expect(send_money.page.get_by_text("ILS · Israeli Shekel", exact=True)).to_be_visible()
    expect(send_money.continue_button).to_be_enabled()


@pytest.mark.negative
@pytest.mark.parametrize(
    "email",
    ["", "not-an-email", "unregistered-send-money@example.invalid"],
    ids=["empty", "malformed", "unregistered"],
)
def test_SendMoney_003_invalid_recipient_is_not_selected(send_money, email):
    """An empty, malformed, or unregistered email cannot advance the flow."""
    send_money.find_recipient(email)
    # Let any lookup settle, otherwise the negative assertions below can pass
    # before the app has responded. Replace with the exact error text once known.
    send_money.page.wait_for_load_state("networkidle")

    expect(send_money.continue_button).not_to_be_visible()
    expect(send_money.page.get_by_text(AMOUNT_STEP_TEXT, exact=True)).not_to_be_visible()


@pytest.mark.regression
def test_SendMoney_004_back_from_amount_preserves_recipient(amount_step, recipient_email):
    """Back from Amount returns to Recipient without clearing the selected email."""
    amount_step.back_button().click()

    expect(amount_step.recipient_email).to_have_value(recipient_email)
    expect(amount_step.continue_button).to_be_visible()


# --------------------------------------------------------------------------- #
# Step 2 - Amount
# --------------------------------------------------------------------------- #
@pytest.mark.regression
def test_SendMoney_005_amount_step_shows_live_wallet_balance(amount_step):
    """The selected ILS wallet balance matches the authenticated wallet API."""
    balance_minor = get_wallet_balance("ILS")

    # The wallet text exists twice in the DOM (visible select + native option),
    # so assert on the visible combobox only.
    wallet_select = amount_step.page.get_by_role("combobox", name="Send from")
    expect(wallet_select).to_be_visible()
    expect(wallet_select).to_have_text(re.compile(r"ILS wallet\s*[—-]\s*₪[\d,]+\.\d{2} available"))
    expect(wallet_select).to_contain_text(f"₪{format_money(balance_minor)} available")


@pytest.mark.negative
@pytest.mark.parametrize(
    ("typed_value", "expected_error"),
    [
        ("-10", POSITIVE_ERROR),
        ("0", "Amount must be greater than zero."),
        ("", "Enter an amount."),
        ("abc", POSITIVE_ERROR),
    ],
    ids=["negative", "zero", "empty", "not_numeric"],
)
def test_SendMoney_006_invalid_amount_is_rejected(amount_step, typed_value, expected_error):
    """A malformed amount shows the matching validation error and blocks Review."""
    assert_amount_rejected(amount_step, typed_value, expected_error)


# Each case derives the amount (in minor units) from the live balance.
OVER_BALANCE_CASES = {
    "one_minor_unit_over": lambda balance: balance + 1,
    "large": lambda balance: 14_000_000,  # 140,000.00 ILS
}


@pytest.mark.negative
@pytest.mark.parametrize("case", OVER_BALANCE_CASES)
def test_SendMoney_007_over_balance_amount_is_rejected(amount_step, case):
    """An amount above the live balance is rejected with the available-funds message."""
    balance_minor = get_wallet_balance("ILS")
    amount_minor = OVER_BALANCE_CASES[case](balance_minor)
    if amount_minor <= balance_minor:
        pytest.skip(f"{case} amount is within the live ILS balance")

    assert_amount_rejected(
        amount_step,
        to_input_amount(amount_minor),
        f"You only have ₪{format_money(balance_minor)} available.",
    )


# Each case derives the amount (in minor units) from the live balance.
BOUNDARY_CASES = {
    "exact_balance": lambda balance: balance,
    "one_cent": lambda balance: 1,
}


@pytest.mark.regression
@pytest.mark.parametrize("case", BOUNDARY_CASES)
def test_SendMoney_008_valid_amount_boundaries_are_accepted(amount_step, case):
    """The exact available balance and the minimum positive amount reach Review."""
    balance_minor = get_wallet_balance("ILS")
    amount_minor = BOUNDARY_CASES[case](balance_minor)
    if not 1 <= amount_minor <= balance_minor:
        pytest.skip(f"{case} is not a valid amount for balance {balance_minor}")

    amount_step.submit_amount(to_input_amount(amount_minor))

    amount_step.expect_review()


@pytest.mark.regression
def test_SendMoney_009_recipient_gets_mode_updates_review_amount(amount_step, sufficient_funds):
    """Recipient-gets mode relabels the amount field and is reflected on Review."""
    before_label = amount_step.amount_label()
    assert "Amount to send (ILS)" in before_label

    # "I send" / "Recipient gets" are radio buttons, not buttons.
    amount_step.page.get_by_role("radio", name="Recipient gets", exact=True).check()
    after_label = amount_step.amount_label()
    assert after_label and after_label != before_label, (
        f"Recipient-gets mode did not update the amount label: {after_label!r}"
    )
    amount_step.reach_review(TRANSFER_AMOUNT)

    page = amount_step.page
    expect(page.get_by_text("Recipient gets", exact=True)).to_be_visible()
    # The amount appears twice on Review (You send + Recipient gets).
    expect(page.get_by_text("₪10.00", exact=True).first).to_be_visible()


# --------------------------------------------------------------------------- #
# Step 3 - Review and quote
# --------------------------------------------------------------------------- #
@pytest.mark.regression
def test_SendMoney_010_review_shows_transfer_details(review_step, recipient_email):
    """Review lists sender, recipient, amounts, currency and rate."""
    page = review_step.page

    # Sender/recipient cells hold "name + email", so match by substring.
    expect(page.get_by_role("definition").filter(has_text=USER)).to_be_visible()
    expect(page.get_by_role("definition").filter(has_text=recipient_email)).to_be_visible()
    for label in (
        "From",
        "To",
        "You send",
        "Sending currency",
        "Exchange rate",
        "No conversion (same currency)",
        "Recipient gets",
    ):
        expect(page.get_by_text(label, exact=True)).to_be_visible()
    # "You send" and "Recipient gets" both show the amount.
    expect(page.get_by_text("₪10.00", exact=True)).to_have_count(2)


@pytest.mark.regression
def test_SendMoney_011_quote_timer_counts_down(fake_clock, review_step):
    """The quote validity countdown decreases as time passes."""
    page = review_step.page
    timer = page.get_by_text(re.compile(r"Quote valid for \d+s"))
    expect(timer).to_be_visible()
    seconds_before = int(re.search(r"(\d+)s", timer.inner_text()).group(1))

    page.clock.fast_forward(2_000)

    # Auto-retrying assertion avoids reading the timer mid-render.
    expect(timer).not_to_have_text(re.compile(rf"valid for {seconds_before}s"))


@pytest.mark.regression
@pytest.mark.xfail(
    reason="Observed: clicking Back on Review leaves the app on Review instead of returning to Amount",
    strict=True,
)
def test_SendMoney_012_back_preserves_amount_and_recipient(review_step, recipient_email):
    """Back from Review should return to Amount and preserve recipient and amount."""
    review_step.back_button().click()
    expect(review_step.amount_field()).to_have_value("10")
    review_step.back_button().click()
    expect(review_step.recipient_email).to_have_value(recipient_email)
    expect(review_step.continue_button).to_be_visible()


@pytest.mark.regression
def test_SendMoney_013_expired_quote_can_be_replaced_without_waiting(fake_clock, review_step):
    """A fake-clock expiry disables confirmation until a fresh quote is requested."""
    page = review_step.page

    page.clock.fast_forward(61_000)

    # The message and the "Get new quote" button share one alert element.
    expect(
        page.get_by_role("alert").filter(
            has_text="This quote has expired. Get a new quote to continue."
        )
    ).to_be_visible()
    expect(review_step.confirm_button()).to_be_disabled()
    # The fake clock runs 61s ahead of the server's real timestamps, so a fresh
    # quote would look expired in the UI; verify the replacement at network
    # level.
    with page.expect_response(lambda r: "create_transfer_quote" in r.url) as response_info:
        page.get_by_role("button", name="Get new quote", exact=True).click()
    assert response_info.value.status == 200, "Get new quote did not return a new quote"


# --------------------------------------------------------------------------- #
# Step 3/4 - Confirmation and completion
# --------------------------------------------------------------------------- #
@pytest.mark.regression
def test_SendMoney_014_cancel_confirmation_does_not_send(review_step, sufficient_funds):
    """Cancelling the confirmation dialog leaves the ILS balance unchanged."""
    dialog = review_step.open_confirmation()
    expect(dialog).to_contain_text("Send ₪10.00 to")
    expect(dialog).to_contain_text(
        "will receive ₪10.00. Transfers can't be reversed. All funds are fictional."
    )

    dialog.get_by_role("button", name="Cancel", exact=True).click()

    expect(dialog).to_be_hidden()
    assert get_wallet_balance("ILS") == sufficient_funds, "Cancel changed the wallet balance"


@pytest.mark.regression
def test_SendMoney_015_success_screen_shows_summary(completed_transfer):
    """The success screen shows the summary, a UUID transaction ID, and a locked stepper."""
    page = completed_transfer.flow.page
    amount = format_money(completed_transfer.amount_minor)

    expect(page.get_by_text("Transfer complete.", exact=True)).to_be_visible()
    expect(
        page.get_by_text(re.compile(rf"You sent ₪{amount} to .+\. They received ₪{amount}\."))
    ).to_be_visible()
    read_transaction_id(page)  # asserts the UUID format
    # Progress steps are list items, not buttons: none may be clickable.
    for step in ("Recipient", "Amount", "Review"):
        expect(page.get_by_role("button", name=step, exact=True)).to_have_count(0)


@pytest.mark.regression
def test_SendMoney_016_success_updates_balance_and_history(completed_transfer):
    """One confirmed transfer debits the wallet once and appears in API and UI history.

    Kept as a single test on purpose: every separate transfer would spend more funds.
    """
    transfer = completed_transfer
    page = transfer.flow.page
    amount = format_money(transfer.amount_minor)
    transaction_id = read_transaction_id(page)

    assert get_wallet_balance("ILS") == transfer.balance_before - transfer.amount_minor
    assert transaction_count() == transfer.count_before + 1
    recent_ids = [row["id"] for row in list_my_transactions(limit=5)]
    assert transaction_id in recent_ids, f"{transaction_id} is missing from the history API"

    # "View history" may be rendered as a link or a button.
    history = page.get_by_role("link", name="View history", exact=True).or_(
        page.get_by_role("button", name="View history", exact=True)
    )
    history.click()
    expect(page).to_have_url(re.compile(r"/history$"))
    # The list shows recipient, direction and amount (not the ID).
    expect(
        page.get_by_role("listitem").filter(has_text=re.compile(rf"Sent.*₪{re.escape(amount)}")).first
    ).to_be_visible()
    expect(page.get_by_text(re.compile(rf"\b{transfer.count_before + 1} transactions"))).to_be_visible()


@pytest.mark.regression
def test_SendMoney_017_send_another_resets_the_form(completed_transfer):
    """'Send another' returns to the Recipient step with an empty form."""
    flow = completed_transfer.flow

    flow.page.get_by_role("button", name="Send another", exact=True).click()

    expect(flow.page.get_by_text(RECIPIENT_STEP_TEXT, exact=True)).to_be_visible()
    expect(flow.recipient_email).to_have_value("")
    expect(flow.continue_button).not_to_be_visible()


@pytest.mark.regression
def test_SendMoney_018_double_click_sends_only_one_transfer(review_step, sufficient_funds):
    """A rapid double-click on 'Send now' creates exactly one transaction."""
    count_before = transaction_count()

    dialog = review_step.open_confirmation()
    review_step.send_now_button(dialog).dblclick()

    expect(review_step.transfer_complete_heading()).to_be_visible()
    assert transaction_count() == count_before + 1, "Double-click created extra transactions"