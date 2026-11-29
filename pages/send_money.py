# from playwright.sync_api import expect

# from pages.dummypay_base import DummyPayBase


# class SendMoney(DummyPayBase):
#     """Page object for the four-step fictional-funds transfer flow."""

#     def __init__(self, page):
#         super().__init__(page)
#         self.heading = page.get_by_role("heading", name="Send Money", exact=True)
#         self.recipient_email = page.get_by_role(
#             "textbox", name="Recipient's email", exact=True
#         )
#         self.find_recipient_button = page.get_by_role(
#             "button", name="Find recipient", exact=True
#         )
#         self.continue_button = page.get_by_role(
#             "button", name="Continue", exact=True
#         )

#     def is_loaded(self):
#         return self.heading.is_visible()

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

# Place at: pages/send_money.py  (replaces the existing page object)
from playwright.sync_api import expect

from pages.dummypay_base import DummyPayBase

RECIPIENT_STEP_TEXT = "Enter the email address of a registered DummyPay user."
AMOUNT_STEP_TEXT = "Choose the wallet to send from and how much."
REVIEW_TEXT = "Check the details. Nothing is sent until you confirm."


class SendMoney(DummyPayBase):
    """Page object for the four-step fictional-funds transfer flow."""

    def __init__(self, page):
        super().__init__(page)
        self.heading = page.get_by_role("heading", name="Send Money", exact=True)
        self.recipient_email = page.get_by_role(
            "textbox", name="Recipient's email", exact=True
        )
        self.find_recipient_button = page.get_by_role(
            "button", name="Find recipient", exact=True
        )
        self.continue_button = page.get_by_role(
            "button", name="Continue", exact=True
        )

    # -- navigation --------------------------------------------------------
    def is_loaded(self):
        """Return True when the Send Money heading is visible."""
        return self.heading.is_visible()

    def open(self):
        """Open the page from the sidebar and wait for it to render."""
        self.page.get_by_role("link", name="Send Money", exact=True).click()
        expect(self.heading).to_be_visible()
        return self

    # -- step 1: recipient -------------------------------------------------
    def find_recipient(self, email):
        """Type an email and press 'Find recipient' (no outcome assertion)."""
        self.recipient_email.fill(email)
        self.find_recipient_button.click()

    def select_recipient(self, email):
        """Find a registered recipient and assert their card and Continue appear."""
        self.find_recipient(email)
        expect(self.page.get_by_text(email, exact=True)).to_be_visible()
        expect(self.continue_button).to_be_visible()

    def continue_to_amount(self):
        """Advance from Recipient to Amount and wait for the Amount step."""
        self.continue_button.click()
        expect(self.page.get_by_text(AMOUNT_STEP_TEXT, exact=True)).to_be_visible()

    def reach_amount(self, email):
        """Complete the Recipient step and land on Amount."""
        self.select_recipient(email)
        self.continue_to_amount()

    # -- step 2: amount ----------------------------------------------------
    def amount_field(self):
        """Return the amount input (a spinbutton, or the last textbox as fallback)."""
        spinbuttons = self.page.get_by_role("spinbutton")
        if spinbuttons.count():
            return spinbuttons.first
        return self.page.get_by_role("textbox").last

    def amount_label(self):
        """Return the visible label text(s) attached to the amount input."""
        return self.amount_field().evaluate(
            "(el) => Array.from(el.labels || [])"
            ".map((label) => label.innerText.trim()).join(' ')"
        )

    def review_button(self):
        """Return the 'Review transfer' button."""
        return self.page.get_by_role("button", name="Review transfer", exact=True)

    def back_button(self):
        """Return the 'Back' button of the current step."""
        return self.page.get_by_role("button", name="Back", exact=True)

    def submit_amount(self, amount):
        """Type an amount and press 'Review transfer' (no outcome assertion)."""
        self.amount_field().fill(str(amount))
        self.review_button().click()

    # -- step 3: review ----------------------------------------------------
    def expect_review(self):
        """Assert the Review step is shown (it has no heading, only this text)."""
        expect(self.page.get_by_text(REVIEW_TEXT, exact=True)).to_be_visible()

    def reach_review(self, amount="10.00"):
        """Submit a valid amount and land on Review."""
        self.submit_amount(amount)
        self.expect_review()

    def confirm_button(self):
        """Return the 'Confirm & send' button."""
        return self.page.get_by_role("button", name="Confirm & send", exact=True)

    def open_confirmation(self):
        """Click 'Confirm & send' and return the confirmation dialog locator."""
        self.confirm_button().click()
        # A lazy locator: it waits for whichever dialog role the app renders
        # (an immediate .count() check would race with the dialog opening).
        return self.page.get_by_role("alertdialog").or_(self.page.get_by_role("dialog"))

    @staticmethod
    def send_now_button(dialog):
        """Return the 'Send now' button inside the confirmation dialog."""
        return dialog.get_by_role("button", name="Send now", exact=True)

    # -- step 4: done ------------------------------------------------------
    def transfer_complete_heading(self):
        """Return the 'Transfer complete' heading."""
        return self.page.get_by_role("heading", name="Transfer complete", exact=True)

    def confirm_transfer(self):
        """Confirm and send, then wait for the success screen."""
        self.send_now_button(self.open_confirmation()).click()
        expect(self.transfer_complete_heading()).to_be_visible()