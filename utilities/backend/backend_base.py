import os

import requests
from dotenv import load_dotenv

load_dotenv()

__all__ = ["rpc", "table"]


URL = "https://vtimmqlnyoyxiwczfdwf.supabase.co"
ANON_KEY = os.environ["SUPABASE_ANON_KEY"]  # publishable key only
EMAIL = os.environ["BACKEND_EMAIL"]
PASSWORD = os.environ["BACKEND_PASSWORD"]

_token = None  # cached access token: we log in once, not before every call


def sign_in(email, password):
    r = requests.post(
        f"{URL}/auth/v1/token?grant_type=password",
        headers={"apikey": ANON_KEY},
        json={"email": email, "password": password},
    )
    r.raise_for_status()
    return r.json().get("access_token")  # access_token, refresh_token, expires_in


def _request(method, path, **kwargs):
    """Send an authenticated request; if the token expired, log in again once."""
    global _token
    for attempt in (1, 2):
        if _token is None:
            _token = sign_in(EMAIL, PASSWORD)
        r = requests.request(
            method,
            f"{URL}{path}",
            headers={"apikey": ANON_KEY, "Authorization": f"Bearer {_token}"},
            **kwargs,
        )
        if r.status_code != 401 or attempt == 2:
            return r
        _token = None


def rpc(fn, params=None):
    """Call a Supabase RPC function and return its JSON response."""
    r = _request("POST", f"/rest/v1/rpc/{fn}", json=params or {})
    if not r.ok:
        raise RuntimeError(f"{fn}: {r.status_code} {r.text}")
    return r.json()


def table(table_name, params=None):
    """Read rows from a Supabase table (REST) and return them as JSON."""
    r = _request("GET", f"/rest/v1/{table_name}", params=params)
    if not r.ok:
        raise RuntimeError(f"{table_name}: {r.status_code} {r.text}")
    return r.json()
