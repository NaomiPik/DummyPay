    


    


import re
from decimal import Decimal
from pages.conversion_page import ConversionPage
from pages.dummypay_base import DummyPayBase
from playwright.sync_api import expect


class WalletsPage(DummyPayBase):
    """
    Page Object for the DummyPay Wallets page.
    Contains wallet locators, actions, and data retrieval methods.
    """
    WALLET_NAMES = {
    "ILS": "Israeli Shekel",
    "EUR": "Euro",
    "USD": "US Dollar",
    "GBP": "British Pound"
}
    def __init__(self, page):
        super().__init__(page)


        # Locator: Add wallet button
        self.add_wallet_button = page.get_by_role(
            "button",
            name="Add wallet"
        )
                # Locate the main Wallets page components.
        self.heading = page.get_by_role(
            "heading", name="Wallets", exact=True
        )


        self.description = page.get_by_text(
            "Each currency wallet keeps its own independent balance.",
            exact=True
        )


        self.total_balance_label = page.get_by_text(
            re.compile(r"^Total balance(?: \(approximate\))?$")
        )
        self.conversion_heading = page.get_by_text(
            "Conversion preview",
            exact=True
        )


        self.exchange_rates_heading = page.get_by_text(
            "Exchange rates",
            exact=True
        )
                # Add wallet dialog locators.
        self.add_wallet_dialog = page.get_by_role("dialog")


        self.add_wallet_dialog_title = (
            self.add_wallet_dialog.get_by_text(
                "Add a currency wallet",
                exact=True
            )
        )


        self.currency_dropdown = (
            self.add_wallet_dialog.get_by_role("combobox")
        )


        self.confirm_add_wallet_button = (
            self.add_wallet_dialog.get_by_role(
                "button", name="Add wallet", exact=True
            )
        )


        self.cancel_add_wallet_button = (
            self.add_wallet_dialog.get_by_role(
                "button", name="Cancel", exact=True
            )
        )


        self.currency_options = page.get_by_role("option")


    def get_wallet_title(self, currency):
        """
        Return the locator for a wallet's currency title.
        """
        name = self.WALLET_NAMES[currency]


        # Locate the exact wallet title
        return self.page.get_by_text(
            f"{currency} · {name}",
            exact=True
        )


    def get_wallet_card(self, currency):
        """
        Locate the wallet card containing the requested
        currency title and available balance.
        """
        title = self.get_wallet_title(currency)


        # Find the closest ancestor containing a balance label
        return title.locator(
            "xpath=ancestor::*["
            ".//*[normalize-space()='Available balance']"
            "][1]"
        )


    def get_wallet_balance(self, currency):
        """
        Retrieve the displayed balance text for a specific
        currency wallet.
        """


        # Locate the wallet card dynamically by currency.
        card = self.get_wallet_card(currency)


        # Locate the available balance label.
        balance_label = card.get_by_text(
            "Available balance",
            exact=True
        )


        # Locate the balance value next to the label.
        balance = balance_label.locator(
            "xpath=following-sibling::*[1]"
        )


        # Wait until the balance is visible.
        expect(balance).to_be_visible(timeout=10000)


        # Return the displayed balance text.
        return balance.inner_text().strip()


    def get_all_wallet_balances(self):
        """
        Return a dictionary containing the displayed
        balances of all four wallet currencies.
        """
        balances = {}


        # Collect each wallet's displayed balance
        for currency in self.WALLET_NAMES:
            balances[currency] = self.get_wallet_balance(
                currency
            )


        return balances
    
    def get_conversion(self):
        """
        Return the conversion calculator
        located inside the Wallets page.
        """
        return ConversionPage(self.page)


    def get_preferred_currency(self):
        """Return the currency of the wallet marked as preferred."""


        preferred_currencies = []


        # Inspect only wallets that exist in the UI.
        for currency in self.get_displayed_wallet_currencies():


            card = self.get_wallet_card(currency)


            preferred_label = card.get_by_text(
                "Preferred",
                exact=True
            )


            # Identify wallets marked as preferred.
            if preferred_label.count() > 0:
                preferred_currencies.append(currency)


        # Verify that exactly one wallet is preferred.
        assert len(preferred_currencies) == 1, (
            f"Expected one preferred wallet, "
            f"got {preferred_currencies}"
        )


        return preferred_currencies[0]
    
    def get_exchange_rate(self, currency, from_currency):
        """Return the displayed exchange rate for a currency pair."""


        # Wait for the exchange rates section.
        expect(
            self.exchange_rates_heading
        ).to_be_visible(timeout=15000)


        # Locate the requested currency pair.
        pair_pattern = (
            rf"1\s+{re.escape(from_currency)}"
            rf"\s→\s{re.escape(currency)}\b"
        )


        pair = self.page.get_by_text(
            re.compile(pair_pattern)
        )


        expect(pair).to_be_visible(timeout=15000)


        # Retrieve the complete exchange rate row.
        row = pair.locator("xpath=..")
        row_text = row.inner_text()


        # Extract the numeric exchange rate.
        match = re.search(
            rf"{pair_pattern}\s+(\d+(?:\.\d+)?)",
            row_text
        )


        assert match, (
            f"Exchange rate not found for "
            f"{from_currency} → {currency}: {row_text}"
        )


        return Decimal(match.group(1))
    
    def wait_until_loaded(self):
        """Wait until the main Wallets page components are visible."""


        expect(self.heading).to_be_visible(timeout=15000)
        expect(self.total_balance_label).to_be_visible(timeout=15000)
        expect(self.conversion_heading).to_be_visible(timeout=15000)
        expect(self.exchange_rates_heading).to_be_visible(timeout=15000)


    def get_displayed_wallet_currencies(self):
        """Return the currencies of all displayed wallet cards."""


        currencies = []


        # Inspect all currencies supported by the application.
        for currency in self.WALLET_NAMES:
            wallet_titles = self.get_wallet_title(currency)


            # Include every visible wallet to detect duplicates.
            for title in wallet_titles.all():
                if title.is_visible():
                    currencies.append(currency)


        return currencies


    def get_wallet_balance_amount(self, currency):
        """Return the displayed wallet balance as a Decimal."""


        # Retrieve the formatted balance from the UI.
        balance_text = self.get_wallet_balance(currency)


        # Remove currency symbols and thousands separators.
        normalized = re.sub(r"[^\d.-]", "", balance_text)


        # Validate the extracted numeric value.
        assert re.fullmatch(r"-?\d+(?:\.\d+)?", normalized), (
            f"Invalid wallet balance: {balance_text!r}"
        )


        return Decimal(normalized)
 
    def get_total_balance_amount(self):
        """Return the displayed total wallet balance as a Decimal."""


        # Locate the total balance value.
        balance = self.total_balance_label.locator(
            "xpath=following-sibling::*[1]"
        )


        expect(balance).to_be_visible(timeout=15000)


        # Retrieve the formatted total balance.
        balance_text = balance.inner_text().strip()


        # Remove currency symbols and formatting characters.
        normalized = re.sub(r"[^\d.-]", "", balance_text)


        # Validate the extracted numeric value.
        assert re.fullmatch(r"-?\d+(?:\.\d+)?", normalized), (
            f"Invalid total balance: {balance_text!r}"
        )


        return Decimal(normalized)


    def open_add_wallet_dialog(self):
        """Open the Add Wallet dialog and wait until it is visible."""


        expect(self.add_wallet_button).to_be_enabled(
            timeout=15000
        )


        self.add_wallet_button.click()


        expect(self.add_wallet_dialog).to_be_visible()


    def open_currency_dropdown(self):
        """Open the available currency selection dropdown."""


        self.currency_dropdown.click()


        expect(self.currency_options.first).to_be_visible()


    def get_available_wallet_currencies(self):
        """Return the currency codes available in the dropdown."""


        # Retrieve all displayed currency option labels.
        options = self.currency_options.all_text_contents()


        # Extract currency codes from labels such as
        # "USD — US Dollar".
        return [
            option.strip().split()[0]
            for option in options
        ]


    def select_wallet_currency(self, currency):
        """Select a currency from the Add Wallet dropdown."""


        # Open the currency selection dropdown.
        self.open_currency_dropdown()


        # Build the expected option label.
        currency_name = self.WALLET_NAMES[currency]


        option = self.page.get_by_role(
            "option",
            name=f"{currency} — {currency_name}",
            exact=True
        )


        expect(option).to_be_visible()


        # Select the requested currency.
        option.click()


        # Verify that wallet creation is now available.
        expect(
            self.confirm_add_wallet_button
        ).to_be_enabled()


    def cancel_wallet_creation(self):
        """Cancel wallet creation and verify that the dialog closes."""


        # Click the Cancel button.
        self.cancel_add_wallet_button.click()


        # Verify that the dialog is closed.
        expect(
            self.add_wallet_dialog
        ).to_be_hidden()


    def confirm_wallet_creation(self):
        """Confirm wallet creation and wait for the dialog to close."""


        # Verify that the confirmation button is enabled.
        expect(
            self.confirm_add_wallet_button
        ).to_be_enabled()


        # Submit the wallet creation request.
        self.confirm_add_wallet_button.click()


        # Wait for the creation dialog to close.
        expect(
            self.add_wallet_dialog
        ).to_be_hidden(timeout=15000)