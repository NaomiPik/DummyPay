# import os

# import requests
# from dotenv import load_dotenv

# load_dotenv()

# __all__ = ["rpc", "table"]


# URL = "https://vtimmqlnyoyxiwczfdwf.supabase.co"
# ANON_KEY = os.environ["SUPABASE_ANON_KEY"]  # publishable key only
# EMAIL = os.environ["BACKEND_EMAIL"]
# PASSWORD = os.environ["BACKEND_PASSWORD"]

# _token = None  # cached access token: we log in once, not before every call


# def sign_in(email, password):
#     r = requests.post(
#         f"{URL}/auth/v1/token?grant_type=password",
#         headers={"apikey": ANON_KEY},
#         json={"email": email, "password": password},
#     )
#     r.raise_for_status()
#     return r.json().get("access_token")  # access_token, refresh_token, expires_in


# def _request(method, path, **kwargs):
#     """Send an authenticated request; if the token expired, log in again once."""
#     global _token
#     for attempt in (1, 2):
#         if _token is None:
#             _token = sign_in(EMAIL, PASSWORD)
#         r = requests.request(
#             method,
#             f"{URL}{path}",
#             headers={"apikey": ANON_KEY, "Authorization": f"Bearer {_token}"},
#             **kwargs,
#         )
#         if r.status_code != 401 or attempt == 2:
#             return r
#         _token = None


# def rpc(fn, params=None):
#     """Call a Supabase RPC function and return its JSON response."""
#     r = _request("POST", f"/rest/v1/rpc/{fn}", json=params or {})
#     if not r.ok:
#         raise RuntimeError(f"{fn}: {r.status_code} {r.text}")
#     return r.json()


# def table(table_name, params=None):
#     """Read rows from a Supabase table (REST) and return them as JSON."""
#     r = _request("GET", f"/rest/v1/{table_name}", params=params)
#     if not r.ok:
#         raise RuntimeError(f"{table_name}: {r.status_code} {r.text}")
#     return r.json()




import os
from functools import cache

import requests
from dotenv import load_dotenv

load_dotenv()

__all__ = ["rpc", "table"]

URL = "https://vtimmqlnyoyxiwczfdwf.supabase.co"
ANON_KEY = os.environ["SUPABASE_ANON_KEY"]
EMAIL = os.environ["BACKEND_EMAIL"]
PASSWORD = os.environ["BACKEND_PASSWORD"]


def sign_in(email, password):
    """Authenticate an account and return its access token."""

    r = requests.post(
        f"{URL}/auth/v1/token?grant_type=password",
        headers={"apikey": ANON_KEY},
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
        "apikey": ANON_KEY,
        "Authorization": f"Bearer {token}"
    })

    return session


def _request(method, path, *, email=None, password=None, **kwargs):
    """Send an authenticated request and retry once after a 401."""

    if (email is None) != (password is None):
        raise ValueError("Both email and password must be provided")

    account_email = email if email is not None else EMAIL
    account_password = password if password is not None else PASSWORD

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
