
# from playwright.sync_api import expect

# from pages.base_page import BasePage


# class DummyPayBase(BasePage):
#     """
#     Base page for authenticated DummyPay pages.
#     Contains shared navigation methods.
#     """

#     def go_to_wallets(self):
#         """
#         Navigate to Wallets and wait for the page content.
#         """

#         from pages.wallets_page import WalletsPage

#         # Click the Wallets navigation link
#         self.page.get_by_role(
#             "link", name="Wallets", exact=True
#         ).click()

#         # Wait for the Wallets URL
#         self.page.wait_for_url("**/wallets")

#         # Wait for the Wallets page heading
#         expect(
#             self.page.get_by_role(
#                 "heading", name="Wallets", exact=True
#             )
#         ).to_be_visible(timeout=15000)

#         # Wait for the wallet cards to be rendered
#         expect(
#             self.page.get_by_text(
#                 "Israeli Shekel", exact=False
#             )
#         ).to_be_visible(timeout=15000)

#         # Return the Wallets page object
#         return WalletsPage(self.page)

#     def go_to_dashboard(self):
#         """
#         Navigate to the Dashboard page.
#         """

#         from pages.dashboard_page import DashboardPage

#         # Click the Dashboard navigation link
#         self.page.get_by_role(
#             "link", name="Dashboard", exact=True
#         ).click()

#         return DashboardPage(self.page)

# import re

# from playwright.sync_api import expect

# from pages.base_page import BasePage

# # The 8 links of the sidebar, in display order
# NAV_LINKS = [
#     "Dashboard",
#     "Wallets",
#     "Send Money",
#     "Transaction History",
#     "Payment Cards",
#     "Bank Accounts",
#     "Notifications",
#     "Profile & Settings",
# ]



# class DummyPayBase(BasePage):
#     """
#     Base page for authenticated DummyPay pages.
#     Contains the shared sidebar navigation methods.
#     """
    
#     @property
#     def nav(self):
#         """The main sidebar navigation."""
#         return self.page.get_by_role("navigation", name="Main")

#     def nav_link(self, name):
#         """Return the sidebar link with the given name."""
#         return self.nav.get_by_role("link", name=re.compile(rf"^{re.escape(name)}"))

#     def go_to_dashboard(self):
#         """Navigate to the Dashboard page."""
#         from pages.dashboard_page import DashboardPage

#         self.nav_link("Dashboard").click()
#         return DashboardPage(self.page)

#     def go_to_wallets(self):
#         """Navigate to Wallets and wait for the page content."""
#         from pages.wallets_page import WalletsPage

#         self.nav_link("Wallets").click()
#         self.page.wait_for_url("**/wallets")

#         expect(
#             self.page.get_by_role("heading", name="Wallets", exact=True)
#         ).to_be_visible(timeout=15000)

#         # Wait for the wallet cards to be rendered
#         expect(
#             self.page.get_by_text("Israeli Shekel", exact=False)
#         ).to_be_visible(timeout=15000)

#         return WalletsPage(self.page)

#     def go_to_bank_accounts(self):
#         """Navigate to the Bank Accounts page."""
#         from pages.bank_accounts import BankAccounts

#         self.nav_link("Bank Accounts").click()
#         return BankAccounts(self.page)

    

#     def go_to_settings(self):
#         """Navigate to Profile & Settings."""
#         from pages.settings_page import SettingsPage

#         self.nav_link("Profile & Settings").click()
#         self.page.wait_for_url("**/settings")
#         return SettingsPage(self.page)



import re

from playwright.sync_api import expect
from pages.base_page import BasePage


# Sidebar links in display order
NAV_LINKS = [
    "Dashboard",
    "Wallets",
    "Send Money",
    "Transaction History",
    "Payment Cards",
    "Bank Accounts",
    "Notifications",
    "Profile & Settings",
]


class DummyPayBase(BasePage):
    """
    Base page for authenticated DummyPay pages.
    Provides shared sidebar navigation methods.
    """

    @property
    def nav(self):
        """Return the main sidebar navigation."""
        return self.page.get_by_role("navigation", name="Main")

    def nav_link(self, name):
        """Locate a sidebar link by its name."""
        return self.nav.get_by_role(
            "link",
            name=re.compile(rf"^{re.escape(name)}")
        )

    def go_to_dashboard(self):
        """Navigate to the Dashboard page."""
        from pages.dashboard_page import DashboardPage

        self.nav_link("Dashboard").click()
        return DashboardPage(self.page)

    def go_to_wallets(self):
        """Navigate to Wallets and wait until its content loads."""
        from pages.wallets_page import WalletsPage

        self.nav_link("Wallets").click()
        self.page.wait_for_url("**/wallets")

        wallets = WalletsPage(self.page)
        wallets.wait_until_loaded()

        return wallets

    def go_to_bank_accounts(self):
        """Navigate to the Bank Accounts page."""
        from pages.bank_accounts import BankAccounts

        self.nav_link("Bank Accounts").click()
        return BankAccounts(self.page)

    def go_to_settings(self):
        """Navigate to Profile & Settings."""
        from pages.settings_page import SettingsPage

        self.nav_link("Profile & Settings").click()
        self.page.wait_for_url("**/settings")

        return SettingsPage(self.page)

    def go_to_transaction_history(self):
        """Navigate to Transaction History and verify page loading."""
        from pages.transaction_history import TransactionHistory

        self.nav_link("Transaction History").click()
        self.page.wait_for_url("**/history")

        history = TransactionHistory(self.page)
        history.wait_until_loaded()

        return history

    def go_to_notifications(self):
        """Navigate to Notifications and wait until the page loads."""
        from pages.notifications_page import NotificationsPage

        self.nav_link("Notifications").click()
        self.page.wait_for_url("**/notifications")

        notifications = NotificationsPage(self.page)
        notifications.wait_until_loaded()

        return notifications
