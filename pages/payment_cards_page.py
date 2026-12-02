from pages.dummypay_base import DummyPayBase


class PaymentCards(DummyPayBase):
    
    def __init__(self, page):
        super().__init__(page)


        # check all headings


        self.main_heading = self.page.get_by_role("heading", name="Payment Cards")
        self.page_subtitle = self.page.get_by_text("Manage your simulated payment cards.", exact=True)
        self.add_card_button = self.page.get_by_role("button", name="Add card")
        self.info_alert = self.page.get_by_role("alert")
        self.empty_title = self.page.get_by_text("No cards yet", exact=True)
        self.empty_description = self.page.get_by_text("Add a simulated card to see it here.", exact=True)


        # check headings in the add payment card


        self.dialog = self.page.get_by_role("dialog", name="Add a simulated card")
        self.dialog_heading = self.dialog.get_by_role("heading", name="Add a simulated card")
        self.cardholder_name = self.dialog.get_by_role("textbox", name="Cardholder name")
        self.card_number = self.dialog.get_by_role("textbox", name="Card number")
        self.expiry = self.dialog.get_by_role("textbox", name="Expiry (MM/YY)")
        self.cvv = self.dialog.get_by_role("textbox", name="CVV")
        self.button_cancel = self.dialog.get_by_role("button", name="Cancel")
        self.button_add_card_dialog = self.dialog.get_by_role("button", name="Add card")
        self.button_close = self.dialog.get_by_role("button", name="Close")


        # Validation error messages


        self.field_errors = self.dialog.locator('[data-slot="field-error"]')


    def click_add_card(self):
        self.add_card_button.click()


    def get_card_container(self, last_four_digits, cardholder_name):
        card_number = self.page.locator(
            f"[aria-label='Card ending in {last_four_digits}']"
        )
        return card_number.locator("xpath=..").filter(
            has_text=cardholder_name
        )