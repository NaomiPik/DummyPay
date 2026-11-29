# Place at: utilities/backend/transfers.py
"""Shared backend helpers for DummyPay transfer tests (UI and API suites).

Conventions:
    * Amounts are integers in minor units (1000 == 10.00 ILS).
    * Every RPC goes through ``backend_base`` (one shared signed-in session),
      except explicit-token requests used by auth and ownership tests.
"""

import base64
import json
import re
import uuid
from datetime import datetime
from decimal import Decimal

import pytest
import requests

from utilities.backend import backend_base
from utilities.backend.backend_base import rpc, table

DEFAULT_TRANSFER_MINOR = 1000
MISSING = object()  # Marks an RPC parameter that must be omitted entirely.
_DEFAULT_TOKEN = object()  # Marks "use the authenticated session token".
_RPC_ERROR = re.compile(r"[^:]+:\s*(\d{3})\s*(.*)", re.DOTALL)


# --------------------------------------------------------------------------- #
# Formatting
# --------------------------------------------------------------------------- #
def format_money(minor):
    """Format minor units as displayed in the UI, e.g. 123456 -> '1,234.56'."""
    return f"{Decimal(minor) / 100:,.2f}"


def to_input_amount(minor):
    """Format minor units for typing into an amount field (no thousands separator)."""
    return f"{Decimal(minor) / 100:.2f}"


def iso_datetime(value):
    """Parse an ISO-8601 timestamp, accepting a trailing 'Z'."""
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


# --------------------------------------------------------------------------- #
# RPC plumbing
# --------------------------------------------------------------------------- #
class RpcResult:
    """Minimal response-like adapter for results coming from ``backend_base.rpc``."""

    def __init__(self, status_code, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload
        self.text = text or (json.dumps(payload) if payload is not None else "")
        self.ok = 200 <= status_code < 300

    def json(self):
        """Return the parsed body."""
        if self._payload is not None:
            return self._payload
        return json.loads(self.text)


def rpc_response(function, params=None, token=_DEFAULT_TOKEN):
    """Call an RPC and return a response object instead of raising on HTTP errors.

    With the default token the shared authenticated helper is used. Passing
    ``token=None`` sends no Authorization header; any other string is sent as
    a bearer token (used for auth and ownership tests).
    """
    if token is _DEFAULT_TOKEN:
        try:
            return RpcResult(200, payload=rpc(function, params))
        except RuntimeError as error:
            match = _RPC_ERROR.match(str(error))
            if not match:
                raise
            return RpcResult(int(match.group(1)), text=match.group(2))

    headers = {"apikey": backend_base.ANON_KEY}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return requests.post(
        f"{backend_base.URL}/rest/v1/rpc/{function}",
        headers=headers,
        json=params or {},
        timeout=15,
    )


def response_object(response):
    """Return the first row of a list payload, or the payload itself."""
    data = response.json()
    return data[0] if isinstance(data, list) and data else data


def assert_client_error(response, label="request"):
    """Assert the call was rejected with a 4xx (a 5xx is a server bug, not a rejection)."""
    assert 400 <= response.status_code < 500, (
        f"{label}: expected a 4xx rejection, got HTTP {response.status_code}: "
        f"{response.text}"
    )


def forge_expired_token():
    """Build a structurally valid but expired, unsigned JWT."""

    def encode(data):
        return base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip("=")

    return (
        f"{encode({'alg': 'none', 'typ': 'JWT'})}."
        f"{encode({'exp': 1, 'sub': str(uuid.uuid4())})}."
    )


# --------------------------------------------------------------------------- #
# Wallets and history
# --------------------------------------------------------------------------- #
def get_wallets(token=None):
    """Return wallet rows (oldest first) for the session user or for ``token``'s user."""
    params = {
        "select": "id,currency,balance_minor,created_at,updated_at",
        "order": "created_at.asc",
    }
    if token is None:
        result = table("wallets", params)
        # backend_base.table returns the raw response; accept parsed rows too.
        return result.json() if hasattr(result, "json") else result
    response = requests.get(
        f"{backend_base.URL}/rest/v1/wallets",
        headers={
            "apikey": backend_base.ANON_KEY,
            "Authorization": f"Bearer {token}",
        },
        params=params,
    )
    if not response.ok:
        raise RuntimeError(f"wallets: {response.status_code} {response.text}")
    return response.json()


def get_wallet_balance(currency, token=None):
    """Return the balance (minor units) of the single wallet in ``currency``."""
    matches = [w for w in get_wallets(token) if w["currency"] == currency]
    if len(matches) != 1:
        raise ValueError(f"Expected one {currency} wallet, found {len(matches)}")
    return matches[0]["balance_minor"]


def wallet_balances(token=None):
    """Return a ``{currency: balance_minor}`` snapshot of all wallets."""
    return {w["currency"]: w["balance_minor"] for w in get_wallets(token)}


def require_ils_balance(minor):
    """Skip the test unless the ILS wallet holds at least ``minor``; return the balance."""
    balance = get_wallet_balance("ILS")
    if balance < minor:
        pytest.skip(f"Need {minor} minor units; current ILS balance is {balance}")
    return balance


def list_my_transactions(limit=20, offset=0):
    """Return a page of the session user's transactions, newest first."""
    return rpc("list_my_transactions", {"p_limit": limit, "p_offset": offset})


def transaction_count():
    """Return the total number of the session user's transactions."""
    rows = list_my_transactions(limit=1)
    return rows[0]["total_count"] if rows else 0


# --------------------------------------------------------------------------- #
# Quotes and transfers
# --------------------------------------------------------------------------- #
def lookup_recipient_response(email):
    """Look up a recipient by email and return the raw response."""
    return rpc_response("lookup_recipient", {"p_email": email})


def lookup_recipient_id(email):
    """Return the user ID registered for ``email``; raise if there is none."""
    response = lookup_recipient_response(email)
    row = response_object(response) if response.ok else None
    if not isinstance(row, dict) or not row.get("user_id"):
        raise ValueError(f"No user ID returned for recipient {email!r}")
    return row["user_id"]


def build_quote_params(recipient_id, **overrides):
    """Build valid quote parameters, applying overrides; ``MISSING`` drops a key."""
    params = {
        "p_recipient_id": recipient_id,
        "p_sending_currency": "ILS",
        "p_amount_minor": DEFAULT_TRANSFER_MINOR,
        "p_input_side": "send",
        **overrides,
    }
    return {key: value for key, value in params.items() if value is not MISSING}


def create_transfer_quote_response(params, token=_DEFAULT_TOKEN):
    """Request a quote and return the raw response."""
    return rpc_response("create_transfer_quote", params, token)


def create_transfer_quote(recipient_id, amount_minor, **overrides):
    """Create an ILS quote and return it; raises on any HTTP error."""
    return rpc(
        "create_transfer_quote",
        build_quote_params(recipient_id, p_amount_minor=amount_minor, **overrides),
    )


def make_quote(recipient_email, amount_minor=1):
    """Create a quote addressed to ``recipient_email``."""
    return create_transfer_quote(lookup_recipient_id(recipient_email), amount_minor)


def _execute_params(quote_id, key):
    return {"p_quote_id": quote_id, "p_idempotency_key": key or str(uuid.uuid4())}


def execute_transfer(quote_id, key=None):
    """Execute a quote (fresh idempotency key unless given) and return the transaction."""
    return rpc("execute_transfer", _execute_params(quote_id, key))


def execute_transfer_response(quote_id, key=None, token=_DEFAULT_TOKEN):
    """Execute a quote and return the raw response."""
    return rpc_response("execute_transfer", _execute_params(quote_id, key), token)


def attempt_transfer(recipient_id, amount_minor):
    """Run quote -> execute and return the response that ended the attempt.

    A rejected quote ends the attempt early; otherwise the execute response
    is returned, so callers can assert the whole pipeline refused the transfer.
    """
    quote_response = create_transfer_quote_response(
        build_quote_params(recipient_id, p_amount_minor=amount_minor)
    )
    if not quote_response.ok:
        return quote_response
    return execute_transfer_response(response_object(quote_response)["quote_id"])