
import re


from playwright.sync_api import Page, expect
from pages.dummypay_base import DummyPayBase




class NotificationsPage(DummyPayBase):
    """Page Object for the DummyPay Notifications page."""


    def __init__(self, page: Page):
        """Initialize the Notifications page locators."""


        super().__init__(page)


        self.heading = page.get_by_role(
            "heading", name="Notifications", exact=True
        )


        self.description = page.get_by_text(
            "Incoming payments and account activity.",
            exact=True
        )
        
        self.filters = page.get_by_role(
            "radiogroup", name="Show notifications"
        )


        self.all_tab = self.filters.get_by_role(
            "radio", name="All", exact=True
        )


        self.unread_tab = self.filters.get_by_role(
            "radio", name=re.compile(r"^Unread(?:\s*\(\d+\))?$")
        )


        self.mark_all_button = page.get_by_role(
            "button", name="Mark all as read", exact=True
        )


        self.mark_read_buttons = page.get_by_role(
            "button", name="Mark read", exact=True
        )


        self.empty_state = page.get_by_text(
            "You're all caught up", exact=True
        )


        self.empty_state_description = page.get_by_text(
            "You'll be notified here when someone sends you money.",
            exact=True
        )


        # Locate notification records within the main content.
        self.notification_list = page.get_by_role(
            "main"
        ).get_by_role("list")


        self.notification_rows = self.notification_list.get_by_role(
            "listitem"
        )
                # Locate the Notifications sidebar link.
                # Locate the Notifications sidebar link by its stable URL.
        self.sidebar_notification_link = page.get_by_role(
            "navigation", name="Main"
        ).locator('a[href="/notifications"]')
        
    def wait_until_loaded(self):
        """Wait until the Notifications page is visible."""
        expect(self.heading).to_be_visible(timeout=15000)
        expect(self.description).to_be_visible(timeout=15000)


    def select_all(self):
        """Display all notifications."""
        self.all_tab.click()


    def select_unread(self):
        """Display unread notifications only."""
        self.unread_tab.click()


    def mark_notification_as_read(self, index: int = 0):
        """Mark an unread notification by its position."""
        button = self.mark_read_buttons.nth(index)
        expect(button).to_be_enabled()
        button.click()


    def mark_all_as_read(self):
        """Mark all unread notifications as read."""
        expect(self.mark_all_button).to_be_enabled()
        self.mark_all_button.click()


    def get_unread_count(self) -> int:
        """Extract the unread count displayed in the filter."""
        text = self.unread_tab.inner_text().strip()


        # Extract the number from a label such as Unread (7).
        match = re.fullmatch(r"Unread(?: \((\d+)\))?", text)


        if not match:
            raise AssertionError(
                f"Unexpected unread label: {text}"
            )


        return int(match.group(1) or 0)


    def get_mark_read_buttons_count(self) -> int:
        """Return the number of visible Mark read buttons."""
        return self.mark_read_buttons.filter(visible=True).count()


    def get_notification_count(self) -> int:
        """Return the number of displayed notification records."""
        return self.notification_rows.count()


    def get_notification_row(self, index: int):
        """Return a notification row by its displayed position."""
        return self.notification_rows.nth(index)