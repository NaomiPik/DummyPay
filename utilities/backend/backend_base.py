import os
from functools import cache

import requests
from dotenv import load_dotenv

load_dotenv()

__all__ = ["rpc", "table"]

URL = "https://vtimmqlnyoyxiwczfdwf.supabase.co"

# Credentials are read lazily (on first use), not when the module is imported.
# This lets UI-only runs and test collection work without backend variables;
# a clear error is raised only when an API call actually needs them.
_ENV_NAMES = {
    "ANON_KEY": "SUPABASE_ANON_KEY",
    "EMAIL": "BACKEND_EMAIL",
    "PASSWORD": "BACKEND_PASSWORD",
}


def _env(name):
    """Return a required environment variable or fail with a clear message."""
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(
            f"Environment variable {name} is required for API calls "
            "(see .env.example)."
        )
    return value


def __getattr__(name):
    """Keep ``backend_base.ANON_KEY`` / ``EMAIL`` / ``PASSWORD`` working (lazy)."""
    if name in _ENV_NAMES:
        return _env(_ENV_NAMES[name])
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def sign_in(email, password):
    """Authenticate an account and return its access token."""

    r = requests.post(
        f"{URL}/auth/v1/token?grant_type=password",
        headers={"apikey": _env("SUPABASE_ANON_KEY")},
        json={"email": email, "password": password},
    )

    r.raise_for_status()
    return r.json().get("access_token")


@cache
def _session(email, password) -> requests.Session:
    """Create and cache a separate session for each account."""

    session = requests.Session()
    token = sign_in(email, password)

    session.headers.update({
        "apikey": _env("SUPABASE_ANON_KEY"),
        "Authorization": f"Bearer {token}"
    })

    return session


def _request(method, path, *, email=None, password=None, **kwargs):
    """Send an authenticated request and retry once after a 401."""

    if (email is None) != (password is None):
        raise ValueError("Both email and password must be provided")

    account_email = email if email is not None else _env("BACKEND_EMAIL")
    account_password = password if password is not None else _env("BACKEND_PASSWORD")

    session = _session(account_email, account_password)

    for attempt in (1, 2):
        r = session.request(
            method,
            f"{URL}{path}",
            **kwargs
        )

        if r.status_code != 401 or attempt == 2:
            return r

        # Clear the cached session and authenticate again.
        _session.cache_clear()
        session = _session(account_email, account_password)

    return r


def rpc(fn, params=None, *, email=None, password=None):
    """Execute an RPC request using the selected account."""

    r = _request(
        "POST",
        f"/rest/v1/rpc/{fn}",
        email=email,
        password=password,
        json=params or {}
    )

    if not r.ok:
        raise RuntimeError(f"{fn}: {r.status_code} {r.text}")

    return r.json()


def table(table_name, params=None, *, email=None, password=None):
    """Retrieve table data using the selected account."""

    r = _request(
        "GET",
        f"/rest/v1/{table_name}",
        email=email,
        password=password,
        params=params
    )

    if not r.ok:
        raise RuntimeError(f"{table_name}: {r.status_code} {r.text}")

    return r.json()
