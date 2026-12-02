"""UI authentication for tests: log in once per account, reuse safely per test.

How it works
------------
1. The first time an account is needed, a real UI login is performed in a
   throwaway browser context and the resulting session (cookies + localStorage)
   is captured. This does not depend on how the application stores its session.
2. Every test still gets its OWN fresh browser context (pytest-playwright's
   default). A private copy of the captured session is seeded into it, so one
   test can never affect another test's browser state.
3. The captured session is refreshed automatically when it gets older than
   ``AUTH_STATE_TTL_SECONDS`` (default 25 minutes, below a typical 1 hour
   access-token lifetime) or when the application rejects it (the test page
   lands on the sign-in form). A second rejection fails with a clear error.

Login through the UI itself is covered by tests/test_login.py and is the only
place where a real login happens for every test.
"""

import copy
import itertools
import json
import os
import time

from playwright.sync_api import Error as PlaywrightError

from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage

AUTH_TTL_SECONDS = int(os.getenv("AUTH_STATE_TTL_SECONDS", "1500"))
# Escape hatch: UI_AUTH_REUSE=0 restores the old behaviour (a real UI login in
# every test) without touching any code.
REUSE_SESSIONS = os.getenv("UI_AUTH_REUSE", "1") != "0"
LOGIN_TIMEOUT_MS = 15_000
SESSION_GRACE_MS = 3_000

_seed_ids = itertools.count(1)


class AuthenticationError(RuntimeError):
    """The application did not accept the credentials / saved session."""


def _wait_until_logged_in(page):
    """Return True once the dashboard is shown, False if the app rejects the login.

    Used after a login click: the sign-in form stays visible while the request
    is in flight, so only an explicit error message counts as a rejection.
    """
    dashboard = DashboardPage(page)
    login = LoginPage(page)
    outcome = (
        dashboard.account_menu
        .or_(login.error_banner)
        .or_(login.email_error)
        .or_(login.password_error)
    )
    try:
        outcome.first.wait_for(state="visible", timeout=LOGIN_TIMEOUT_MS)
    except PlaywrightError:
        return False
    return dashboard.account_menu.is_visible()


def _session_was_accepted(page):
    """Return True if a page opened with a saved session shows the dashboard.

    If the sign-in form appears first, the application may still be finishing
    its own session check, so it gets a short grace period before the session
    is declared rejected (rejection triggers one fresh login, see below).
    """
    dashboard = DashboardPage(page)
    login = LoginPage(page)
    try:
        dashboard.account_menu.or_(login.sign_in_button).first.wait_for(
            state="visible", timeout=LOGIN_TIMEOUT_MS
        )
        if dashboard.account_menu.is_visible():
            return True
        dashboard.account_menu.wait_for(state="visible", timeout=SESSION_GRACE_MS)
    except PlaywrightError:
        return False
    return True


class AuthStateStore:
    """Session-wide cache: one real UI login per account, handed out as copies."""

    def __init__(self, browser, context_args, base_url, ttl=AUTH_TTL_SECONDS,
                 clock=time.monotonic):
        self._browser = browser
        self._context_args = context_args
        self.base_url = base_url
        self._ttl = ttl
        self._clock = clock
        self._states = {}        # email -> (captured_at, storage_state)
        self.login_count = 0     # number of real UI logins performed

    def get(self, email, password, force_refresh=False):
        """Return a private copy of the account's saved session."""
        entry = self._states.get(email)
        expired = entry is None or self._clock() - entry[0] >= self._ttl
        if force_refresh or expired:
            self._states[email] = (self._clock(), self._capture(email, password))
        return copy.deepcopy(self._states[email][1])

    def invalidate(self, email):
        """Forget an account's saved session (the next ``get`` logs in again)."""
        self._states.pop(email, None)

    def _capture(self, email, password):
        """Log in through the UI in a throwaway context and save the session."""
        context = self._browser.new_context(**self._context_args)
        try:
            page = context.new_page()
            login = LoginPage(page)
            login.open(self.base_url)
            login.login(email, password)
            self.login_count += 1
            if not _wait_until_logged_in(page):
                raise AuthenticationError(
                    "UI login was rejected by the application "
                    "(check the account credentials in the environment)."
                )
            return context.storage_state()
        finally:
            context.close()


def _seed_session(page, state):
    """Put a saved session into the test's own browser context."""
    context = page.context
    if state.get("cookies"):
        context.add_cookies(state["cookies"])

    origins = [
        {"origin": o["origin"], "items": o.get("localStorage", [])}
        for o in state.get("origins", [])
        if o.get("localStorage")
    ]
    if not origins:
        return

    # Seed localStorage before any page script runs. A per-seed flag stored in
    # sessionStorage makes it happen only once per tab, so reloading the page
    # after the application logs the user out does not silently log in again.
    flag = f"__qa_auth_seed_{next(_seed_ids)}"
    context.add_init_script(
        "(() => {"
        f"  const origins = {json.dumps(origins)};"
        "  try {"
        f"    if (sessionStorage.getItem({json.dumps(flag)})) return;"
        "    for (const o of origins) {"
        "      if (location.origin !== o.origin) continue;"
        "      for (const it of o.items) localStorage.setItem(it.name, it.value);"
        f"      sessionStorage.setItem({json.dumps(flag)}, '1');"
        "    }"
        "  } catch (e) {}"
        "})();"
    )


def _login_through_ui(page, base_url, email, password):
    """Old behaviour: a real UI login on the test's own page (UI_AUTH_REUSE=0)."""
    login = LoginPage(page)
    login.open(base_url)
    login.login(email, password)
    if not _wait_until_logged_in(page):
        raise AuthenticationError(
            "UI login was rejected by the application "
            "(check the account credentials in the environment)."
        )
    return DashboardPage(page)


def open_authenticated_dashboard(page, store, email, password):
    """Return the Dashboard for ``email`` using the test's own ``page``.

    Uses the saved session; if the application does not accept it, logs in once
    more with a fresh session before giving up.
    """
    if not REUSE_SESSIONS:
        return _login_through_ui(page, store.base_url, email, password)

    for attempt in (1, 2):
        state = store.get(email, password, force_refresh=(attempt == 2))
        if attempt == 2:
            page.context.clear_cookies()
        _seed_session(page, state)
        page.goto(store.base_url)
        if _session_was_accepted(page):
            return DashboardPage(page)
        store.invalidate(email)
    raise AuthenticationError(
        "The application rejected a freshly created session; "
        "authentication is not working for this account."
    )
