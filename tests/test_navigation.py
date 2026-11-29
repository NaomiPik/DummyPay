

import re

import pytest
from playwright.sync_api import expect

from config import BASE_URL
from pages.dummypay_base import NAV_LINKS

# Expected page path for each sidebar link
NAV_PATHS = {
    "Dashboard": "/",
    "Wallets": "/wallets",
    "Send Money": "/send",
    "Transaction History": "/history",
    "Payment Cards": "/cards",
    "Bank Accounts": "/bank-accounts",
    "Notifications": "/notifications",
    "Profile & Settings": "/settings",
}


@pytest.mark.smoke
@pytest.mark.parametrize("name", NAV_LINKS)
def test_NAV_001_sidebar_link_is_visible(logged_in, name):
    """Each sidebar link is displayed."""
    expect(logged_in.nav_link(name)).to_be_visible()


@pytest.mark.smoke
def test_NAV_002_sidebar_has_exactly_8_links(logged_in):
    """No link is missing and no extra link was added."""
    expect(logged_in.nav.get_by_role("link")).to_have_count(len(NAV_LINKS))


@pytest.mark.regression
@pytest.mark.parametrize("name,path", NAV_PATHS.items())
def test_NAV_003_sidebar_link_navigates(logged_in, name, path):
    """Clicking a sidebar link opens the matching page."""
    logged_in.nav_link(name).click()
    expected_url = f"{BASE_URL.rstrip('/')}{path}"
    expect(logged_in.page).to_have_url(re.compile(rf"^{re.escape(expected_url)}/?$"))