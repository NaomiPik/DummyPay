import random
import re
from decimal import Decimal

import pytest
from playwright.sync_api import expect

from config import BASE_URL, RECIPIENT_EMAIL
from pages.wallets_page import WalletsPage
from utilities.backend.backend_base import rpc, table
from utilities.backend.transaction_api import send_funds
from utilities.backend.wallets_api import get_wallet_summary
from utilities.consts import CURENCY, CURRENCY_SYMBOLS

# Tests that send money need a recipient account (TRANSFER_RECIPIENT in .env)
needs_recipient = pytest.mark.skipif(
    not RECIPIENT_EMAIL, reason="TRANSFER_RECIPIENT is not set"
)


# ---------------------------------------------------------------- helpers

def count_transactions():
    return rpc("list_my_transactions", {"p_limit": 1, "p_offset": 0})[0]["total_count"]


# ------------------------------------------------------------------ smoke

@pytest.mark.smoke
def test_DASH_001_dashboard_loads(logged_in):
    """All the main components of the dashboard are displayed."""
    page = logged_in.page
    expect(logged_in.heading).to_be_visible()
    expect(logged_in.welcome).to_be_visible()
    expect(logged_in.send_money).to_be_visible()
    expect(logged_in.simulated_banner).to_be_visible()
    expect(logged_in.account_menu).to_be_visible()

    # Dashboard sections
    expect(logged_in.total_card).to_be_visible()
    expect(page.get_by_role("heading", name="Your balances", level=2)).to_be_visible()
    for section in ["Recent transactions", "Exchange rates", "Recent notifications"]:
        expect(page.get_by_text(section, exact=True)).to_be_visible()


@pytest.mark.smoke
def test_DASH_002_wallet_cards_match_api(logged_in):
    summary = get_wallet_summary()[0]
    page = logged_in.page

    expect(page.get_by_text("Available balance", exact=True)).to_have_count(
        summary["wallet_count"]
    )
    expect(page.get_by_text("Preferred", exact=True)).to_have_count(1)
    assert WalletsPage(page).get_preferred_currency() == summary["preferred_currency"]


@pytest.mark.smoke
def test_DASH_003_total_balance_matches_api(logged_in):
    summary = get_wallet_summary()[0]
    total_text = f"{Decimal(summary['total_minor']) / 100:,.2f}"
    symbol = CURRENCY_SYMBOLS[summary["preferred_currency"]]

    expect(logged_in.total_card).to_contain_text(
        re.compile(rf"{re.escape(symbol)}\s*{re.escape(total_text)}")
    )


# ------------------------------------------------------------- regression

@pytest.mark.regression
def test_DASH_004_rates_widget_matches_wallets_page(logged_in):
    if get_wallet_summary()[0]["preferred_currency"] != "ILS":
        pytest.skip("The rates widget is ILS-based only when ILS is preferred")

    dashboard_rates = {cur: logged_in.read_rate("ILS", cur) for cur in ("EUR", "GBP", "USD")}
    assert all(rate > 0 for rate in dashboard_rates.values())

    wallets = logged_in.go_to_wallets()
    for currency, rate in dashboard_rates.items():
        assert wallets.get_exchange_rate(currency, from_currency="ILS") == rate, currency


@pytest.mark.regression
@needs_recipient
def test_DASH_005_transfer_updates_dashboard(logged_in):
    """After an API transfer the total drops and the history shows it."""
    page = logged_in.page
    amount = random.randint(101, 999)          # minor units: 347 = ₪3.47

    summary = get_wallet_summary()[0]
    if summary["preferred_currency"] != "ILS":
        pytest.skip("Test assumes ILS is the preferred currency")

    tx = send_funds(RECIPIENT_EMAIL, amount, CURENCY.ILS)
    assert tx["status"] == "completed"

    expected_total = f"{Decimal(summary['total_minor'] - amount) / 100:,.2f}"
    amount_text = f"{Decimal(amount) / 100:,.2f}"
    recipient_name = tx["recipient_display_name"]

    page.reload()    # the dashboard loads its data on page load

    expect(logged_in.total_card).to_contain_text(
        re.compile(rf"₪\s*{re.escape(expected_total)}")
    )

    # Newest matching history row: recipient name and a minus sign + amount
    row = page.get_by_role("listitem").filter(
        has_text=re.compile(
            rf"To {re.escape(recipient_name)}"
            rf".*[-\u2212]\s*₪\s*{re.escape(amount_text)}"
        )
    ).first
    expect(row).to_be_visible()


@pytest.mark.regression
@pytest.mark.parametrize("link,destination,path", [
    ("Recent transactions", "Transaction History", "/history"),
    ("Recent notifications", "Notifications", "/notifications"),
    ("Send money", "Send Money", "/send"),
])
def test_DASH_006_links_open_correct_page(logged_in, link, destination, path):
    page = logged_in.page
    if link == "Send money":
        logged_in.send_money.click()
    else:
        page.get_by_text(link, exact=True).locator(
            "xpath=following::a[normalize-space()='View all'][1]"
        ).click()
    expect(page).to_have_url(re.compile(rf"{re.escape(path)}$"))
    expect(page.get_by_role("heading", name=destination, exact=True)).to_be_visible()


@pytest.mark.regression
def test_DASH_007_recent_transactions_match_api(logged_in):
    """The dashboard lists the newest transactions, newest first, as the API does."""
    page = logged_in.page
    api_rows = rpc("list_my_transactions", {"p_limit": 5, "p_offset": 0})

    # Transaction rows are the list items that contain a button
    rows = page.get_by_role("listitem").filter(has=page.get_by_role("button"))
    expect(rows).to_have_count(len(api_rows))

    for i, tx in enumerate(api_rows):          # same index = same order
        sent = tx["direction"] == "sent"
        minor = tx["sending_amount_minor"] if sent else tx["receiving_amount_minor"]
        currency = tx["sending_currency"] if sent else tx["receiving_currency"]
        symbol = CURRENCY_SYMBOLS[currency]
        amount = f"{Decimal(minor) / 100:,.2f}"
        counterparty = tx["recipient_display_name"] if sent else tx["sender_display_name"]

        row = rows.nth(i)
        if counterparty:                       # the initial grant has no counterparty
            expect(row).to_contain_text(counterparty)
        expect(row).to_contain_text(f"{symbol}{amount}")

        has_minus = re.search(rf"[-−]\s*{re.escape(symbol)}", row.inner_text())
        assert bool(has_minus) == sent, f"Wrong sign in row {i}: {row.inner_text()!r}"


@pytest.mark.regression
def test_DASH_009_latest_notification_matches_api(logged_in):
    """The newest notification in the API is shown in the notifications widget."""
    rows = table("notifications", {"select": "*", "order": "created_at.desc", "limit": "1"})
    if not rows:
        pytest.skip("The account has no notifications")
    latest = rows[0]

    item = logged_in.page.get_by_role("listitem").filter(has_text=latest["message"]).first
    expect(item).to_be_visible()
    expect(item).to_contain_text(latest["title"])


@pytest.mark.regression
def test_DASH_011_balance_cards_format(logged_in):
    """Each card shows its own currency symbol and two decimals (zero as 0.00)."""
    wallets = WalletsPage(logged_in.page)
    for currency, symbol in CURRENCY_SYMBOLS.items():
        balance = wallets.get_wallet_balance(currency)
        assert re.fullmatch(
            rf"{re.escape(symbol)}\d{{1,3}}(,\d{{3}})*\.\d{{2}}", balance
        ), f"{currency}: unexpected balance format {balance!r}"


# --------------------------------------------------------------- negative

@pytest.mark.negative
def test_DASH_N01_dashboard_requires_login(page):
    """Without logging in, the app root shows sign-in, not the dashboard."""
    page.goto(BASE_URL)
    expect(page.get_by_role("button", name="Sign in")).to_be_visible()
    expect(page.get_by_role("heading", name="Dashboard", level=1)).not_to_be_visible()


@pytest.mark.negative
@needs_recipient
def test_DASH_N02_failed_transfer_changes_nothing(logged_in):
    """A rejected transfer must not change the total or the history."""
    summary = get_wallet_summary()[0]
    currency = summary["preferred_currency"]
    count_before = count_transactions()

    with pytest.raises(RuntimeError, match="INSUFFICIENT_FUNDS"):
        send_funds(RECIPIENT_EMAIL, summary["total_minor"] + 1, currency)

    assert get_wallet_summary()[0]["total_minor"] == summary["total_minor"]
    assert count_transactions() == count_before

    logged_in.page.reload()
    total_text = f"{Decimal(summary['total_minor']) / 100:,.2f}"
    symbol = CURRENCY_SYMBOLS[currency]
    expect(logged_in.total_card).to_contain_text(
        re.compile(rf"{re.escape(symbol)}\s*{re.escape(total_text)}")
    )