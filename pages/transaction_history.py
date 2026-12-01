import re
from playwright.sync_api import Page, Locator, expect
from pages.dummypay_base import DummyPayBase




class TransactionHistory(DummyPayBase):
    """Page Object for the Transaction History page."""


    def __init__(self, page: Page):
        """Initialize page locators."""


        super().__init__(page)


        # Main page components.
        self.heading = page.get_by_role(
            "heading", name="Transaction History", exact=True
        )
        self.description = page.get_by_text(
            "All transfers you've sent and received.", exact=True
        )


        # Filter labels.
        self.from_date_label = page.get_by_text("From date", exact=True)
        self.to_date_label = page.get_by_text("To date", exact=True)
        self.type_label = page.get_by_text("Type", exact=True)
        self.currency_label = page.get_by_text("Currency", exact=True)


        # Filter controls.
        self.from_date_input = page.get_by_role(
            "textbox", name="From date", exact=True
        )
        self.to_date_input = page.get_by_role(
            "textbox", name="To date", exact=True
        )
        self.type_dropdown = page.get_by_role(
            "combobox", name="Type", exact=True
        )
        self.currency_dropdown = page.get_by_role(
            "combobox", name="Currency", exact=True
        )
        self.clear_button = page.get_by_role(
            "button", name="Clear", exact=True
        )


        # Transaction records.
        self.transaction_list = page.get_by_role(
            "main"
        ).get_by_role("list")


        self.transaction_rows = self.transaction_list.get_by_role(
            "listitem"
        )


                # Pagination controls.
        self.previous_button = page.get_by_role(
             "button", name="Previous", exact=True
        )
        self.next_button = page.get_by_role(
            "button", name="Next", exact=True
        )
        self.page_indicator = page.get_by_text(
            re.compile(r"^Page \d+ of \d+$")
        )


        # Transaction details modal.
        self.details_modal = page.get_by_role("dialog")


    def wait_until_loaded(self):
        """Wait for the main page controls to load."""


        expect(self.heading).to_be_visible(timeout=15000)
        expect(self.type_dropdown).to_be_visible()
        expect(self.currency_dropdown).to_be_visible()


    def wait_for_transactions(self):
        """Wait until at least one transaction is visible."""


        expect(self.transaction_rows.first).to_be_visible(
            timeout=15000
        )


    def wait_for_transaction_count(self, expected_count: int):
        """Wait for the expected number of rows, including zero."""


        expect(self.transaction_rows).to_have_count(
            expected_count,
            timeout=15000
        )


    def get_transaction_count(self) -> int:
        """Return the number of displayed transactions."""


        return self.transaction_rows.count()


    def get_transactions_text(self) -> list[str]:
        """Return the displayed text of all transaction rows."""


        return self.transaction_rows.all_inner_texts()


    def _select_dropdown(self, dropdown: Locator, value: str):
        """Select an option from a custom dropdown."""


        dropdown.click()


        self.page.get_by_role(
            "option", name=value, exact=True
        ).click()


        expect(dropdown).to_have_text(value)
        expect(dropdown).to_have_attribute("aria-expanded", "false")


    def select_transaction_type(self, transaction_type: str):
        """Filter transactions by direction."""


        self._select_dropdown(
            self.type_dropdown, transaction_type
        )


    def select_currency(self, currency: str):
        """Filter transactions by currency."""


        self._select_dropdown(
            self.currency_dropdown, currency
        )


    def _set_date(self, date_input: Locator, date_value: str):
        """Fill a date input and verify its value."""


        date_input.fill(date_value)
        expect(date_input).to_have_value(date_value)


    def set_from_date(self, date_value: str):
        """Set the start date in YYYY-MM-DD format."""


        self._set_date(self.from_date_input, date_value)


    def set_to_date(self, date_value: str):
        """Set the end date in YYYY-MM-DD format."""


        self._set_date(self.to_date_input, date_value)


    def clear_filters(self):
        """Reset all transaction filters."""


        self.clear_button.click()


    def go_to_next_page(self):
        """Navigate to the next transaction page."""


        self.next_button.click()


    def go_to_previous_page(self):
        """Navigate to the previous transaction page."""


        self.previous_button.click()


    def open_transaction_details(self, index: int):
        """Open the details modal for a selected transaction."""


        self.transaction_rows.nth(index).get_by_role(
            "button"
        ).click()


        expect(self.details_modal).to_be_visible(timeout=15000)


    def get_transaction_details_modal(self):
        """Return the transaction details modal."""


        return self.details_modal


    def close_transaction_details(self):
        """Close the transaction details modal."""


        self.details_modal.get_by_role(
            "button", name="Close", exact=True
        ).click()


        expect(self.details_modal).to_be_hidden()
        self.wait_for_transactions()