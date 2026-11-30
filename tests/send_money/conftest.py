# Place at: tests/send_money/conftest.py
"""Fixtures shared by the Send Money UI and API suites."""

from dataclasses import dataclass

import pytest

from config import RECIPIENT_EMAIL
from pages.send_money import SendMoney
from utilities.backend.transfers import (
    DEFAULT_TRANSFER_MINOR,
    lookup_recipient_id,
    require_ils_balance,
    to_input_amount,
    transaction_count,
)


@pytest.fixture(scope="session")
def recipient_email():
    """Configured transfer recipient; skips every dependent test when unset."""
    if not RECIPIENT_EMAIL:
        pytest.skip("TRANSFER_RECIPIENT is not set")
    return RECIPIENT_EMAIL


@pytest.fixture(scope="session")
def recipient_id(recipient_email):
    """User ID of the configured recipient."""
    return lookup_recipient_id(recipient_email)


@pytest.fixture
def sufficient_funds():
    """Skip unless the ILS wallet can cover one default transfer; return the balance."""
    return require_ils_balance(DEFAULT_TRANSFER_MINOR)


@pytest.fixture
def fake_clock(logged_in):
    """Install Playwright's fake clock (request it BEFORE any step fixture)."""
    logged_in.page.clock.install()


@pytest.fixture
def send_money(logged_in):
    """Send Money page opened on the Recipient step."""
    return SendMoney(logged_in.page).open()


@pytest.fixture
def amount_step(send_money, recipient_email):
    """Send Money page advanced to the Amount step."""
    send_money.reach_amount(recipient_email)
    return send_money


@pytest.fixture
def review_step(sufficient_funds, amount_step):
    """Send Money page advanced to Review with a default-sized transfer."""
    amount_step.reach_review(to_input_amount(DEFAULT_TRANSFER_MINOR))
    return amount_step


@dataclass(frozen=True)
class CompletedTransfer:
    """State captured around one successful UI transfer."""

    flow: SendMoney
    amount_minor: int
    balance_before: int
    count_before: int


@pytest.fixture
def completed_transfer(review_step, sufficient_funds):
    """Perform one transfer through the UI and return what was captured around it."""
    count_before = transaction_count()
    review_step.confirm_transfer()
    return CompletedTransfer(
        flow=review_step,
        amount_minor=DEFAULT_TRANSFER_MINOR,
        balance_before=sufficient_funds,
        count_before=count_before,
    )