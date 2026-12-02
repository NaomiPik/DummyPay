from playwright.sync_api import expect
from pages.dummypay_base import DummyPayBase


class SettingsPage(DummyPayBase):
    """Profile & Settings page."""

    def __init__(self, page):
        super().__init__(page)
        self.heading = page.get_by_role("heading", name="Profile & Settings", level=1)
        self.profile_card = page.get_by_text("Your account details.").locator(
            "xpath=ancestor::div[contains(., 'User ID')][1]"
        )
        self.name_input = page.get_by_label("Display name")
        self.save_button = page.get_by_role("button", name="Save", exact=True)
        self.name_toast = page.get_by_text("Display name updated.")
        self.name_error = page.get_by_text("Display name must be at least 2 characters.")
        self.currency_select = page.get_by_role("combobox", name="Currency")
        self.change_button = page.get_by_role("button", name="Change", exact=True)

    # ---- display name
    def get_display_name(self):
        return self.name_input.input_value()

    def rename(self, new_name):
        """Type a new name, save it and wait for the confirmation toast."""
        self.name_input.fill(new_name)
        self.save_button.click()
        expect(self.name_toast).to_be_visible()

    # ---- currency
    def pick_currency(self, currency, wallet_name):
        self.currency_select.click()
        self.page.get_by_role(
            "option", name=f"{currency} — {wallet_name}", exact=True
        ).click()

    def confirm_dialog(self, currency):
        return self.page.get_by_role(
            "alertdialog", name=f"Change preferred currency to {currency}?"
        )

    def change_currency(self, currency, wallet_name):
        """Pick a currency and confirm the change (does nothing if it is already current)."""
        self.pick_currency(currency, wallet_name)
        if self.change_button.is_enabled():
            self.change_button.click()
            dialog = self.confirm_dialog(currency)
            expect(dialog).to_be_visible()
            dialog.get_by_role("button", name="Confirm change").click()
            expect(dialog).to_be_hidden(timeout=15000)

    def restore_display_name(self, name):
        """Cleanup helper: put the saved name back; does nothing if it is already saved."""
        self.name_input.fill(name)
        try:
            expect(self.save_button).to_be_enabled(timeout=1000)
        except AssertionError:
            return
        self.save_button.click()
        expect(self.name_toast).to_be_visible()