from decimal import ROUND_HALF_UP, Decimal
import re

import pytest
from playwright.sync_api import expect

from config import USER, WALLET_NAMES
from pages.wallets_page import WalletsPage
from utilities.backend.wallets_api import get_wallet_summary
from utilities.consts import CURRENCY_SYMBOLS


@pytest.fixture
def settings(logged_in):
    return logged_in.go_to_settings()

def restore_display_name(self, name):
        """Cleanup helper: put the saved name back; does nothing if it is already saved."""
        self.name_input.fill(name)
        try:
            expect(self.save_button).to_be_enabled(timeout=1000)
        except AssertionError:
            return
        self.save_button.click()
        expect(self.name_toast).to_be_visible()


# ------------------------------------------------------------------ smoke

@pytest.mark.smoke
def test_SET_001_settings_page_loads(settings):
    """The page title and its three cards are displayed."""
    expect(settings.heading).to_be_visible()
    expect(settings.profile_card).to_be_visible()
    expect(settings.name_input).to_be_visible()
    expect(settings.currency_select).to_be_visible()


@pytest.mark.smoke
def test_SET_002_profile_details_match_account(settings):
    """The profile card shows the logged-in email and the API preferred currency."""
    currency = get_wallet_summary()[0]["preferred_currency"]
    expect(settings.profile_card).to_contain_text(USER)
    expect(settings.profile_card).to_contain_text(
        f"{currency} — {WALLET_NAMES[currency]}"
    )


# ----------------------------------------------------------- display name

@pytest.mark.regression
def test_SET_003_save_disabled_without_change(settings):
    expect(settings.save_button).to_be_disabled()


@pytest.mark.regression
def test_SET_004_save_enabled_after_change(settings):
    original = settings.get_display_name()
    settings.name_input.fill(original + " X")
    expect(settings.save_button).to_be_enabled()

    settings.name_input.fill(original)
    expect(settings.save_button).to_be_disabled()


@pytest.mark.regression
def test_SET_005_saving_name_updates_profile(settings):
    original = settings.get_display_name()
    new_name = original + " TEST"
    try:
        settings.rename(new_name)
        expect(settings.profile_card).to_contain_text(new_name)
        expect(settings.save_button).to_be_disabled()
    finally:
        # settings.rename(original)               # always restore the name
        settings.restore_display_name(original)

# @pytest.mark.regression
# def test_SET_006_two_character_name_is_accepted(settings):
#     """Boundary: exactly 2 characters is the shortest valid name."""
#     original = settings.get_display_name()
#     try:
#         settings.rename("AB")
#         expect(settings.name_error).not_to_be_visible()
#         expect(settings.profile_card).to_contain_text("AB")
#     finally:
#         settings.rename(original)
@pytest.mark.regression
def test_SET_006_two_character_name_is_accepted(settings):
    """Boundary: exactly 2 characters is the shortest valid name."""
    original = settings.get_display_name()
    new_name = "AB" if original != "AB" else "CD"   # must differ from the saved name
    try:
        settings.rename(new_name)
        expect(settings.name_error).not_to_be_visible()
        expect(settings.profile_card).to_contain_text(new_name)
        expect(settings.name_input).to_have_value(new_name)
        expect(settings.save_button).to_be_disabled()
    finally:
        settings.restore_display_name(original)


@pytest.mark.negative
@pytest.mark.parametrize("bad_name", ["", "   ", "A"], ids=["empty", "spaces", "one_char"])
def test_SET_007_invalid_name_is_rejected(settings, bad_name):
    """Empty, spaces-only and 1-character names show an error and are not saved."""
    original = settings.get_display_name()

    settings.name_input.fill(bad_name)
    settings.save_button.click()

    expect(settings.name_error).to_be_visible()
    expect(settings.name_toast).not_to_be_visible()

    settings.page.reload()                       # the server value must be unchanged
    expect(settings.name_input).to_have_value(original)


# --------------------------------------------------------------- currency

@pytest.mark.regression
def test_SET_008_change_disabled_for_current_currency(settings):
    expect(settings.change_button).to_be_disabled()


@pytest.mark.negative
def test_SET_009_cancel_confirmation_keeps_currency(logged_in, settings):
    """The dialog opens with the right title; Cancel leaves the preference unchanged."""
    original = get_wallet_summary()[0]["preferred_currency"]
    target = "USD" if original != "USD" else "EUR"

    settings.pick_currency(target, WALLET_NAMES[target])
    expect(settings.change_button).to_be_enabled()
    settings.change_button.click()

    dialog = settings.confirm_dialog(target)
    expect(dialog).to_be_visible()
    expect(dialog).to_contain_text("Existing balances are not converted")
    dialog.get_by_role("button", name="Cancel").click()
    expect(dialog).to_be_hidden()

    assert get_wallet_summary()[0]["preferred_currency"] == original

    dashboard = settings.go_to_dashboard()
    expect(
        WalletsPage(dashboard.page).get_wallet_card(original).get_by_text("Preferred", exact=True)
    ).to_be_visible()


@pytest.mark.regression
@pytest.mark.parametrize("target", ["USD", "EUR", "GBP"])
def test_SET_010_confirming_currency_change_updates_total(logged_in, target):
    """Confirming a new preferred currency re-expresses the total using the rate."""
    before = get_wallet_summary()[0]
    original = before["preferred_currency"]
    if target == original:
        pytest.skip("Target equals the current preferred currency")

    # Expected total = old total x the rate displayed on the dashboard
    rate = logged_in.read_rate(original, target)
    expected_minor = (Decimal(before["total_minor"]) * rate).quantize(
        Decimal(1), rounding=ROUND_HALF_UP
    )

    try:
        settings = logged_in.go_to_settings()
        settings.change_currency(target, WALLET_NAMES[target])

        dashboard = settings.go_to_dashboard()
        dashboard.page.reload()
        expect(dashboard.heading).to_be_visible()

        after = get_wallet_summary()[0]
        assert after["preferred_currency"] == target
        assert abs(Decimal(after["total_minor"]) - expected_minor) <= 1, (
            f"Expected ~{expected_minor}, got {after['total_minor']}"
        )

        amount_text = f"{Decimal(after['total_minor']) / 100:,.2f}"
        symbol = CURRENCY_SYMBOLS[target]
        expect(dashboard.total_card).to_contain_text(
            re.compile(rf"{re.escape(symbol)}\s*{re.escape(amount_text)}")
        )
        expect(dashboard.total_card).to_contain_text(f"shown in {target}")
        expect(
            WalletsPage(dashboard.page).get_wallet_card(target).get_by_text("Preferred", exact=True)
        ).to_be_visible()
    finally:
        logged_in.go_to_settings().change_currency(original, WALLET_NAMES[original])