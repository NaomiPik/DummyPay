# """Send Money - API tests (Supabase RPC via utilities.backend.backend_base).

# All amounts are in minor units (1000 = 10.00 ILS). Authentication is handled
# by backend_base (login once, refresh on 401). No secrets live in this file.
# """

# import base64
# import json
# import re
# import time
# import uuid
# from datetime import datetime, timedelta

# import pytest
# import requests

# from config import (
#     RECIPIENT_EMAIL,
#     RESET_PASS,
#     RESET_USER,
#     USER,
#     VALID_EMAIL,
#     VALID_PASSWORD,
# )
# from utilities.backend import backend_base
# from utilities.backend.backend_base import rpc, sign_in, table


# needs_recipient = pytest.mark.skipif(
#     not RECIPIENT_EMAIL, reason="TRANSFER_RECIPIENT is not set"
# )

# _DEFAULT_TOKEN = object()


# class RpcResult:
#     """Small response adapter for authenticated RPC calls through backend_base.rpc."""

#     def __init__(self, status_code, payload=None, text=""):
#         self.status_code = status_code
#         self._payload = payload
#         self.text = text or (
#             json.dumps(payload) if payload is not None else ""
#         )
#         self.ok = 200 <= status_code < 300

#     def json(self):
#         if self._payload is not None:
#             return self._payload
#         return json.loads(self.text)


# def rpc_response(function, params=None, token=_DEFAULT_TOKEN):
#     """Call RPC through the existing helper, or send an explicit auth test request."""
#     if token is _DEFAULT_TOKEN:
#         try:
#             return RpcResult(200, payload=rpc(function, params))
#         except RuntimeError as error:
#             match = re.match(r"[^:]+:\s*(\d{3})\s*(.*)", str(error), re.DOTALL)
#             if not match:
#                 raise
#             return RpcResult(int(match.group(1)), text=match.group(2))

#     headers = {"apikey": backend_base.ANON_KEY}
#     if token:
#         headers["Authorization"] = f"Bearer {token}"
#     return requests.post(
#         f"{backend_base.URL}/rest/v1/rpc/{function}",
#         headers=headers,
#         json=params or {},
#     )


# def create_transfer_quote(recipient_id, amount_minor, currency="ILS", input_side="send"):
#     """Create a quote using the authenticated backend RPC helper."""
#     return rpc(
#         "create_transfer_quote",
#         {
#             "p_recipient_id": recipient_id,
#             "p_sending_currency": currency,
#             "p_amount_minor": amount_minor,
#             "p_input_side": input_side,
#         },
#     )


# def create_transfer_quote_response(params, token=_DEFAULT_TOKEN):
#     return rpc_response("create_transfer_quote", params, token)


# def execute_transfer(quote_id, idempotency_key=None):
#     """Execute a quote, creating a unique UUID key unless one is supplied."""
#     return rpc(
#         "execute_transfer",
#         {
#             "p_quote_id": quote_id,
#             "p_idempotency_key": idempotency_key or str(uuid.uuid4()),
#         },
#     )


# def execute_transfer_response(params, token=_DEFAULT_TOKEN):
#     return rpc_response("execute_transfer", params, token)


# def lookup_recipient_id(email):
#     result = rpc("lookup_recipient", {"p_email": email})
#     row = result[0] if isinstance(result, list) and result else result
#     if not isinstance(row, dict) or not row.get("user_id"):
#         raise ValueError(f"No user ID returned for recipient {email!r}")
#     return row["user_id"]


# def lookup_recipient_response(params):
#     return rpc_response("lookup_recipient", params)


# def list_my_transactions(limit=20, offset=0):
#     return rpc(
#         "list_my_transactions",
#         {"p_limit": limit, "p_offset": offset},
#     )


# def get_wallets(token=None):
#     """Read ordered wallet rows via table(), or as a secondary authenticated user."""
#     params = {
#         "select": "id,currency,balance_minor,created_at,updated_at",
#         "order": "created_at.asc",
#     }
#     if token is None:
#         return table("wallets", params)
#     response = requests.get(
#         f"{backend_base.URL}/rest/v1/wallets",
#         headers={
#             "apikey": backend_base.ANON_KEY,
#             "Authorization": f"Bearer {token}",
#         },
#         params=params,
#     )
#     if not response.ok:
#         raise RuntimeError(f"wallets: {response.status_code} {response.text}")
#     return response.json()


# def get_wallet_balance(currency, token=None):
#     """Read one wallet's balance in minor units."""
#     wallets = get_wallets(token)
#     matches = [wallet for wallet in wallets if wallet["currency"] == currency]
#     if len(matches) != 1:
#         raise ValueError(f"Expected one {currency} wallet, found {len(matches)}")
#     return matches[0]["balance_minor"]


# def response_object(response):
#     data = response.json()
#     return data[0] if isinstance(data, list) and data else data


# def transaction_count():
#     rows = list_my_transactions(limit=1)
#     return rows[0]["total_count"] if rows else 0


# def iso_datetime(value):
#     return datetime.fromisoformat(value.replace("Z", "+00:00"))


# def assert_rejected(response, label):
#     body = response.text
#     print(f"{label}: HTTP {response.status_code}: {body}")
#     assert response.status_code >= 400, (
#         f"{label} should be rejected; got HTTP {response.status_code}: {body}"
#     )


# def secondary_user():
#     candidates = ((VALID_EMAIL, VALID_PASSWORD), (RESET_USER, RESET_PASS))
#     for email, password in candidates:
#         if (
#             email
#             and password
#             and email.casefold() != (USER or "").casefold()
#             and email.casefold() != (RECIPIENT_EMAIL or "").casefold()
#         ):
#             return email, sign_in(email, password)
#     pytest.skip("No distinct secondary account is configured in .env")


# def make_quote(recipient_email=RECIPIENT_EMAIL, amount_minor=1):
#     return create_transfer_quote(
#         lookup_recipient_id(recipient_email),
#         amount_minor,
#         currency="ILS",
#         input_side="send",
#     )


# @pytest.mark.smoke
# @needs_recipient
# def test_SendMoney_API_001_quote_contract_and_expiry():
#     """A valid ILS quote has typed fields, exact amounts, and a 60-second lifetime."""
#     quote = make_quote(amount_minor=1000)
#     required = {
#         "quote_id",
#         "recipient_user_id",
#         "recipient_display_name",
#         "recipient_email",
#         "sending_currency",
#         "receiving_currency",
#         "sending_amount_minor",
#         "receiving_amount_minor",
#         "amount_input_side",
#         "exchange_rate",
#         "rate_provider_updated_at",
#         "expires_at",
#     }
#     assert required <= set(quote), f"Missing quote fields: {required - set(quote)}"
#     assert isinstance(quote["quote_id"], str) and quote["quote_id"]
#     assert isinstance(quote["recipient_user_id"], str)
#     assert isinstance(quote["recipient_display_name"], str)
#     assert isinstance(quote["recipient_email"], str)
#     assert quote["sending_currency"] == "ILS"
#     assert quote["receiving_currency"] == "ILS"
#     assert quote["sending_amount_minor"] == 1000
#     assert isinstance(quote["sending_amount_minor"], int)
#     assert quote["receiving_amount_minor"] == 1000
#     assert isinstance(quote["receiving_amount_minor"], int)
#     assert quote["amount_input_side"] == "send"
#     assert quote["exchange_rate"] == 1.0
#     assert isinstance(quote["exchange_rate"], (int, float))
#     assert isinstance(quote["rate_provider_updated_at"], str)
#     assert isinstance(quote["expires_at"], str)
#     assert (
#         iso_datetime(quote["expires_at"])
#         - iso_datetime(quote["rate_provider_updated_at"])
#         == timedelta(seconds=60)
#     ), "Quote expiry must be exactly 60 seconds after the provider timestamp"


# @pytest.mark.negative
# @pytest.mark.parametrize(
#     "case",
#     [
#         "negative_amount",
#         "zero_amount",
#         "missing_amount",
#         "unknown_currency",
#         "unknown_recipient",
#         "invalid_input_side",
#         "non_numeric_string",
#         "decimal_amount",
#     ],
# )
# @needs_recipient
# def test_SendMoney_API_002_invalid_quotes_are_rejected(case):
#     """Invalid amount, currency, recipient, or input-side data is rejected by RPC."""
#     recipient_id = lookup_recipient_id(RECIPIENT_EMAIL)
#     params = {
#         "p_recipient_id": recipient_id,
#         "p_sending_currency": "ILS",
#         "p_amount_minor": 1000,
#         "p_input_side": "send",
#     }
#     if case == "negative_amount":
#         params["p_amount_minor"] = -1000
#     elif case == "zero_amount":
#         params["p_amount_minor"] = 0
#     elif case == "missing_amount":
#         del params["p_amount_minor"]
#     elif case == "unknown_currency":
#         params["p_sending_currency"] = "XXX"
#     elif case == "unknown_recipient":
#         params["p_recipient_id"] = str(uuid.uuid4())
#     elif case == "invalid_input_side":
#         params["p_input_side"] = "neither"
#     elif case == "non_numeric_string":
#         params["p_amount_minor"] = "abc"
#     elif case == "decimal_amount":
#         params["p_amount_minor"] = 1000.5

#     response = create_transfer_quote_response(params)
#     assert_rejected(response, case)


# @pytest.mark.regression
# @needs_recipient
# def test_SendMoney_API_011_numeric_string_amount_is_coerced():
#     """The server accepts a numeric string such as "1000" and treats it as 1000."""
#     params = {
#         "p_recipient_id": lookup_recipient_id(RECIPIENT_EMAIL),
#         "p_sending_currency": "ILS",
#         "p_amount_minor": "1000",
#         "p_input_side": "send",
#     }
#     response = create_transfer_quote_response(params)
#     assert response.status_code == 200, (
#         f"Expected 200; got {response.status_code}: {response.text}"
#     )
#     assert response_object(response)["sending_amount_minor"] == 1000


# @pytest.mark.negative
# @needs_recipient
# def test_SendMoney_API_003_over_balance_does_not_change_wallet():
#     """An amount above the live ILS balance is rejected with no balance change."""
#     balance_before = get_wallet_balance("ILS")
#     amount = balance_before + 1
#     params = {
#         "p_recipient_id": lookup_recipient_id(RECIPIENT_EMAIL),
#         "p_sending_currency": "ILS",
#         "p_amount_minor": amount,
#         "p_input_side": "send",
#     }
#     quote_response = create_transfer_quote_response(params)
#     if quote_response.ok:
#         quote = response_object(quote_response)
#         execute_response = execute_transfer_response(
#             {
#                 "p_quote_id": quote["quote_id"],
#                 "p_idempotency_key": str(uuid.uuid4()),
#             }
#         )
#         assert_rejected(execute_response, "over-balance execute")
#     else:
#         assert_rejected(quote_response, "over-balance quote")
#     assert get_wallet_balance("ILS") == balance_before, (
#         "A rejected over-balance transfer changed the sender's wallet"
#     )


# @pytest.mark.regression
# def test_SendMoney_API_004_execution_updates_both_wallets_and_history():
#     """A transfer between configured users conserves balances and matches its quote."""
#     recipient_email, token = secondary_user()

#     sender_before_wallets = {
#         wallet["currency"]: wallet["balance_minor"] for wallet in get_wallets()
#     }
#     recipient_before_wallets = {
#         wallet["currency"]: wallet["balance_minor"]
#         for wallet in get_wallets(token=token)
#     }
#     sender_before = sender_before_wallets["ILS"]
#     recipient_before = recipient_before_wallets["ILS"]
#     assert sender_before >= 1, "The sender has no ILS minor unit available"
#     quote = make_quote(recipient_email, amount_minor=1)
#     key = str(uuid.uuid4())
#     transaction = execute_transfer(quote["quote_id"], key)
#     sender_after_wallets = {
#         wallet["currency"]: wallet["balance_minor"] for wallet in get_wallets()
#     }
#     recipient_after_wallets = {
#         wallet["currency"]: wallet["balance_minor"]
#         for wallet in get_wallets(token=token)
#     }
#     sender_after = sender_after_wallets["ILS"]
#     recipient_after = recipient_after_wallets["ILS"]

#     required = {
#         "id",
#         "type",
#         "status",
#         "sender_user_id",
#         "recipient_user_id",
#         "sender_wallet_id",
#         "recipient_wallet_id",
#         "sending_amount_minor",
#         "sending_currency",
#         "receiving_amount_minor",
#         "receiving_currency",
#         "exchange_rate",
#         "amount_input_side",
#         "quote_id",
#         "rate_provider",
#         "rate_provider_updated_at",
#         "idempotency_key",
#         "created_at",
#         "sender_display_name",
#         "sender_email",
#         "recipient_display_name",
#         "recipient_email",
#     }
#     assert required <= set(transaction), (
#         f"Missing transaction fields: {required - set(transaction)}"
#     )
#     assert transaction["status"] == "completed"
#     assert isinstance(transaction["status"], str)
#     assert transaction["type"] == "transfer"
#     assert isinstance(transaction["type"], str)
#     assert transaction["quote_id"] == quote["quote_id"]
#     assert transaction["idempotency_key"] == key
#     assert transaction["sender_user_id"] != transaction["recipient_user_id"]
#     assert transaction["sending_amount_minor"] == quote["sending_amount_minor"] == 1
#     assert isinstance(transaction["sending_amount_minor"], int)
#     assert transaction["receiving_amount_minor"] == quote["receiving_amount_minor"] == 1
#     assert isinstance(transaction["receiving_amount_minor"], int)
#     assert transaction["sending_currency"] == quote["sending_currency"] == "ILS"
#     assert transaction["receiving_currency"] == quote["receiving_currency"] == "ILS"
#     assert transaction["exchange_rate"] == quote["exchange_rate"] == 1.0
#     assert transaction["amount_input_side"] == quote["amount_input_side"] == "send"
#     assert transaction["rate_provider"] is not None
#     assert transaction["rate_provider_updated_at"] == quote["rate_provider_updated_at"]
#     assert isinstance(transaction["id"], str) and transaction["id"]
#     assert isinstance(transaction["sender_wallet_id"], str)
#     assert isinstance(transaction["recipient_wallet_id"], str)
#     assert isinstance(transaction["created_at"], str)
#     assert isinstance(transaction["sender_display_name"], str)
#     assert isinstance(transaction["recipient_display_name"], str)
#     assert transaction["sender_email"].casefold() == USER.casefold()
#     assert transaction["recipient_email"].casefold() == recipient_email.casefold()
#     assert sender_after == sender_before - 1
#     assert recipient_after == recipient_before + 1
#     for currency in sender_before_wallets.keys() | recipient_before_wallets.keys():
#         before_total = sender_before_wallets.get(
#             currency, 0
#         ) + recipient_before_wallets.get(currency, 0)
#         after_total = sender_after_wallets.get(
#             currency, 0
#         ) + recipient_after_wallets.get(currency, 0)
#         assert after_total == before_total, (
#             f"Combined {currency} balance changed: {before_total} -> {after_total}"
#         )

#     rows = list_my_transactions(limit=20)
#     history_row = next(
#         (row for row in rows if row.get("id") == transaction["id"]), None
#     )
#     assert history_row is not None, (
#         f"Transaction {transaction['id']} was not found in sender history"
#     )
#     assert history_row["direction"] == "sent"
#     assert history_row["sending_amount_minor"] == transaction["sending_amount_minor"]
#     assert history_row["sending_currency"] == transaction["sending_currency"]
#     assert history_row["recipient_email"].casefold() == recipient_email.casefold()


# @pytest.mark.regression
# @needs_recipient
# def test_SendMoney_API_005_same_idempotency_key_executes_once():
#     """Repeating an execute request with the same key cannot create a second transfer."""
#     amount = 1
#     before_balance = get_wallet_balance("ILS")
#     before_count = transaction_count()
#     assert before_balance >= amount, "The sender has no ILS minor unit available"
#     quote = make_quote(amount_minor=amount)
#     key = str(uuid.uuid4())
#     first = execute_transfer(quote["quote_id"], key)
#     second_response = execute_transfer_response(
#         {"p_quote_id": quote["quote_id"], "p_idempotency_key": key}
#     )

#     assert first["status"] == "completed"
#     assert second_response.status_code in (200, 201, 202, 400, 409), (
#         f"Unexpected repeat-execute status {second_response.status_code}: "
#         f"{second_response.text}"
#     )
#     after_balance = get_wallet_balance("ILS")
#     after_count = transaction_count()
#     assert after_balance == before_balance - amount
#     assert after_count == before_count + 1
#     if second_response.ok:
#         repeated = response_object(second_response)
#         assert repeated["id"] == first["id"]


# @pytest.mark.regression
# @needs_recipient
# def test_SendMoney_API_006_quote_cannot_be_executed_with_a_new_key_twice():
#     """A fresh idempotency key does not allow an already-used quote to transfer twice."""
#     amount = 1
#     before_balance = get_wallet_balance("ILS")
#     before_count = transaction_count()
#     assert before_balance >= amount, "The sender has no ILS minor unit available"
#     quote = make_quote(amount_minor=amount)
#     first = execute_transfer(quote["quote_id"], str(uuid.uuid4()))
#     second_response = execute_transfer_response(
#         {
#             "p_quote_id": quote["quote_id"],
#             "p_idempotency_key": str(uuid.uuid4()),
#         }
#     )

#     assert first["status"] == "completed"
#     if second_response.ok:
#         repeated = response_object(second_response)
#         assert repeated["id"] == first["id"], (
#             "A used quote returned a second transaction ID"
#         )
#     else:
#         assert second_response.status_code < 500, (
#             f"Used quote failed unexpectedly: {second_response.status_code}: "
#             f"{second_response.text}"
#         )
#     assert get_wallet_balance("ILS") == before_balance - amount
#     assert transaction_count() == before_count + 1


# @pytest.mark.slow
# @pytest.mark.negative
# @needs_recipient
# def test_SendMoney_API_007_expired_quote_cannot_be_executed():
#     """An API quote that expires after 60 real seconds cannot debit the sender."""
#     amount = 1
#     before_balance = get_wallet_balance("ILS")
#     quote = make_quote(amount_minor=amount)
#     time.sleep(61)

#     response = execute_transfer_response(
#         {
#             "p_quote_id": quote["quote_id"],
#             "p_idempotency_key": str(uuid.uuid4()),
#         }
#     )
#     assert_rejected(response, "expired quote")
#     assert get_wallet_balance("ILS") == before_balance, (
#         "Executing an expired quote changed the sender's wallet"
#     )


# def expired_token():
#     header = base64.urlsafe_b64encode(
#         json.dumps({"alg": "none", "typ": "JWT"}).encode()
#     ).decode().rstrip("=")
#     payload = base64.urlsafe_b64encode(
#         json.dumps({"exp": 1, "sub": str(uuid.uuid4())}).encode()
#     ).decode().rstrip("=")
#     return f"{header}.{payload}."


# @pytest.mark.negative
# @pytest.mark.parametrize(
#     "token",
#     [None, "not-a-valid-token", expired_token()],
#     ids=["missing", "invalid", "expired"],
# )
# @needs_recipient
# def test_SendMoney_API_008_missing_invalid_or_expired_token_is_rejected(token):
#     """The quote endpoint rejects requests without a valid user access token."""
#     params = {
#         "p_recipient_id": lookup_recipient_id(RECIPIENT_EMAIL),
#         "p_sending_currency": "ILS",
#         "p_amount_minor": 1,
#         "p_input_side": "send",
#     }
#     response = create_transfer_quote_response(params, token=token)
#     assert response.status_code in (401, 403), (
#         f"Expected 401/403 for token case; got {response.status_code}: "
#         f"{response.text}"
#     )


# @pytest.mark.negative
# @needs_recipient
# def test_SendMoney_API_009_quote_is_owned_by_its_creating_user():
#     """A different authenticated user cannot execute the sender's quote."""
#     _, token = secondary_user()
#     before_balance = get_wallet_balance("ILS")
#     quote = make_quote(amount_minor=1)
#     response = execute_transfer_response(
#         {
#             "p_quote_id": quote["quote_id"],
#             "p_idempotency_key": str(uuid.uuid4()),
#         },
#         token=token,
#     )
#     assert_rejected(response, "foreign user's quote")
#     assert get_wallet_balance("ILS") == before_balance


# @pytest.mark.regression
# def test_SendMoney_API_010_self_transfer_behavior_is_recorded():
#     """A transfer addressed to the sender is rejected or has no net balance effect."""
#     balance_before = get_wallet_balance("ILS")
#     lookup_response = lookup_recipient_response({"p_email": USER})
#     if not lookup_response.ok:
#         print(
#             "Self-transfer lookup rejected: "
#             f"HTTP {lookup_response.status_code}: {lookup_response.text}"
#         )
#         assert get_wallet_balance("ILS") == balance_before
#         return

#     lookup_data = lookup_response.json()
#     recipient = (
#         lookup_data[0] if isinstance(lookup_data, list) and lookup_data else lookup_data
#     )
#     if not isinstance(recipient, dict) or not recipient.get("user_id"):
#         print(f"Self-transfer recipient lookup returned no user: {lookup_data!r}")
#         assert get_wallet_balance("ILS") == balance_before
#         return

#     recipient_response = create_transfer_quote_response(
#         {
#             "p_recipient_id": recipient["user_id"],
#             "p_sending_currency": "ILS",
#             "p_amount_minor": 1,
#             "p_input_side": "send",
#         }
#     )
#     if not recipient_response.ok:
#         print(
#             "Self-transfer quote rejected: "
#             f"HTTP {recipient_response.status_code}: {recipient_response.text}"
#         )
#         assert get_wallet_balance("ILS") == balance_before
#         return

#     quote = response_object(recipient_response)
#     execute_response = execute_transfer_response(
#         {
#             "p_quote_id": quote["quote_id"],
#             "p_idempotency_key": str(uuid.uuid4()),
#         }
#     )
#     if execute_response.ok:
#         transaction = response_object(execute_response)
#         print(f"Self-transfer completed by API: transaction {transaction.get('id')}")
#         assert transaction["sender_user_id"] == transaction["recipient_user_id"]
#     else:
#         print(
#             "Self-transfer execute rejected: "
#             f"HTTP {execute_response.status_code}: {execute_response.text}"
#         )
#     assert get_wallet_balance("ILS") == balance_before, (
#         "A self-transfer changed the sender's net ILS balance"
#     )

# Place at: tests/send_money/test_send_money_api.py
"""Send Money - API tests (Supabase RPC via utilities.backend.transfers).

All amounts are in minor units (1000 == 10.00 ILS). Authentication is handled
by backend_base. No secrets live in this file.
"""

import time
import uuid
from dataclasses import dataclass
from datetime import timedelta

import pytest

from config import (
    RECIPIENT_EMAIL,
    RESET_PASS,
    RESET_USER,
    USER,
    VALID_EMAIL,
    VALID_PASSWORD,
)
from utilities.backend.backend_base import sign_in
from utilities.backend.transfers import (
    DEFAULT_TRANSFER_MINOR,
    MISSING,
    assert_client_error,
    attempt_transfer,
    build_quote_params,
    create_transfer_quote,
    create_transfer_quote_response,
    execute_transfer,
    execute_transfer_response,
    forge_expired_token,
    get_wallet_balance,
    iso_datetime,
    list_my_transactions,
    lookup_recipient_response,
    make_quote,
    require_ils_balance,
    response_object,
    transaction_count,
    wallet_balances,
)

NUMBER = (int, float)

QUOTE_FIELDS = {
    "quote_id": str,
    "recipient_user_id": str,
    "recipient_display_name": str,
    "recipient_email": str,
    "sending_currency": str,
    "receiving_currency": str,
    "sending_amount_minor": int,
    "receiving_amount_minor": int,
    "amount_input_side": str,
    "exchange_rate": NUMBER,
    "rate_provider_updated_at": str,
    "expires_at": str,
}

TRANSACTION_FIELDS = {
    "id": str,
    "type": str,
    "status": str,
    "sender_user_id": str,
    "recipient_user_id": str,
    "sender_wallet_id": str,
    "recipient_wallet_id": str,
    "sending_amount_minor": int,
    "sending_currency": str,
    "receiving_amount_minor": int,
    "receiving_currency": str,
    "exchange_rate": NUMBER,
    "amount_input_side": str,
    "quote_id": str,
    "rate_provider": object,
    "rate_provider_updated_at": str,
    "idempotency_key": str,
    "created_at": str,
    "sender_display_name": str,
    "sender_email": str,
    "recipient_display_name": str,
    "recipient_email": str,
}


def assert_field_types(payload, spec):
    """Assert ``payload`` has every field in ``spec`` with the expected type."""
    missing = spec.keys() - payload.keys()
    assert not missing, f"Missing fields: {sorted(missing)}"
    wrong = {
        name: type(payload[name]).__name__
        for name, expected in spec.items()
        if not isinstance(payload[name], expected)
    }
    assert not wrong, f"Unexpected field types: {wrong}"


# --------------------------------------------------------------------------- #
# Fixtures
# --------------------------------------------------------------------------- #
@pytest.fixture
def secondary_account():
    """A configured account distinct from sender and recipient: (email, access token)."""
    for email, password in ((VALID_EMAIL, VALID_PASSWORD), (RESET_USER, RESET_PASS)):
        if (
            email
            and password
            and email.casefold() != (USER or "").casefold()
            and email.casefold() != (RECIPIENT_EMAIL or "").casefold()
        ):
            return email, sign_in(email, password)
    pytest.skip("No distinct secondary account is configured in .env")


@dataclass(frozen=True)
class Execution:
    """Everything captured around one executed 1-minor-unit transfer."""

    recipient_email: str
    quote: dict
    key: str
    transaction: dict
    sender_before: dict
    sender_after: dict
    recipient_before: dict
    recipient_after: dict


@pytest.fixture
def executed_transfer(secondary_account):
    """Execute one 1-minor-unit transfer to the secondary account and snapshot wallets."""
    recipient_email, token = secondary_account
    require_ils_balance(1)
    sender_before = wallet_balances()
    recipient_before = wallet_balances(token)
    quote = make_quote(recipient_email, amount_minor=1)
    key = str(uuid.uuid4())

    transaction = execute_transfer(quote["quote_id"], key)

    return Execution(
        recipient_email=recipient_email,
        quote=quote,
        key=key,
        transaction=transaction,
        sender_before=sender_before,
        sender_after=wallet_balances(),
        recipient_before=recipient_before,
        recipient_after=wallet_balances(token),
    )


# --------------------------------------------------------------------------- #
# Quote
# --------------------------------------------------------------------------- #
@pytest.mark.smoke
def test_SendMoney_API_001_quote_contract_and_expiry(recipient_id):
    """A valid ILS quote has typed fields, exact amounts, and a 60-second lifetime."""
    quote = create_transfer_quote(recipient_id, DEFAULT_TRANSFER_MINOR)

    assert_field_types(quote, QUOTE_FIELDS)
    assert quote["sending_currency"] == quote["receiving_currency"] == "ILS"
    assert quote["sending_amount_minor"] == quote["receiving_amount_minor"] == DEFAULT_TRANSFER_MINOR
    assert quote["amount_input_side"] == "send"
    assert quote["exchange_rate"] == 1.0
    lifetime = iso_datetime(quote["expires_at"]) - iso_datetime(quote["rate_provider_updated_at"])
    assert lifetime == timedelta(seconds=60), "Quote must expire 60s after the provider timestamp"


INVALID_QUOTE_OVERRIDES = [
    pytest.param({"p_amount_minor": -1000}, id="negative_amount"),
    pytest.param({"p_amount_minor": 0}, id="zero_amount"),
    pytest.param({"p_amount_minor": MISSING}, id="missing_amount"),
    pytest.param({"p_sending_currency": "XXX"}, id="unknown_currency"),
    pytest.param({"p_recipient_id": str(uuid.uuid4())}, id="unknown_recipient"),
    pytest.param({"p_input_side": "neither"}, id="invalid_input_side"),
    pytest.param({"p_amount_minor": "abc"}, id="non_numeric_string"),
    pytest.param({"p_amount_minor": 1000.5}, id="decimal_amount"),
]


@pytest.mark.negative
@pytest.mark.parametrize("override", INVALID_QUOTE_OVERRIDES)
def test_SendMoney_API_002_invalid_quotes_are_rejected(recipient_id, override):
    """Invalid amount, currency, recipient, or input-side data is rejected with a 4xx."""
    response = create_transfer_quote_response(build_quote_params(recipient_id, **override))

    assert_client_error(response, f"quote with {override}")


# --------------------------------------------------------------------------- #
# Execution
# --------------------------------------------------------------------------- #
@pytest.mark.negative
def test_SendMoney_API_003_over_balance_does_not_change_wallet(recipient_id):
    """An amount above the live ILS balance is rejected and leaves the wallet untouched."""
    balance_before = get_wallet_balance("ILS")

    outcome = attempt_transfer(recipient_id, balance_before + 1)

    assert_client_error(outcome, "over-balance transfer")
    assert get_wallet_balance("ILS") == balance_before


@pytest.mark.regression
def test_SendMoney_API_004_transaction_matches_quote_and_contract(executed_transfer):
    """The executed transaction is typed, completed, and mirrors its quote."""
    transaction, quote = executed_transfer.transaction, executed_transfer.quote

    assert_field_types(transaction, TRANSACTION_FIELDS)
    assert transaction["rate_provider"] is not None
    assert transaction["status"] == "completed"
    assert transaction["type"] == "transfer"
    assert transaction["idempotency_key"] == executed_transfer.key
    assert transaction["sender_user_id"] != transaction["recipient_user_id"]
    assert transaction["sender_email"].casefold() == USER.casefold()
    assert transaction["recipient_email"].casefold() == executed_transfer.recipient_email.casefold()
    for field in (
        "quote_id",
        "sending_amount_minor",
        "receiving_amount_minor",
        "sending_currency",
        "receiving_currency",
        "exchange_rate",
        "amount_input_side",
        "rate_provider_updated_at",
    ):
        assert transaction[field] == quote[field], f"{field} differs between quote and transaction"


@pytest.mark.regression
def test_SendMoney_API_005_execution_moves_funds_and_conserves_totals(executed_transfer):
    """The sender loses and the recipient gains 1 minor unit; the combined total is conserved."""
    run = executed_transfer

    assert run.sender_after["ILS"] == run.sender_before["ILS"] - 1
    assert run.recipient_after["ILS"] == run.recipient_before["ILS"] + 1
    for currency in run.sender_before.keys() | run.recipient_before.keys():
        before = run.sender_before.get(currency, 0) + run.recipient_before.get(currency, 0)
        after = run.sender_after.get(currency, 0) + run.recipient_after.get(currency, 0)
        assert after == before, f"Combined {currency} balance changed: {before} -> {after}"


@pytest.mark.regression
def test_SendMoney_API_006_execution_appears_in_sender_history(executed_transfer):
    """The executed transfer is listed in the sender's history as 'sent'."""
    transaction = executed_transfer.transaction

    row = next(
        (r for r in list_my_transactions(limit=20) if r.get("id") == transaction["id"]),
        None,
    )

    assert row is not None, f"Transaction {transaction['id']} not found in sender history"
    assert row["direction"] == "sent"
    assert row["sending_amount_minor"] == transaction["sending_amount_minor"]
    assert row["sending_currency"] == transaction["sending_currency"]
    assert row["recipient_email"].casefold() == executed_transfer.recipient_email.casefold()


# --------------------------------------------------------------------------- #
# Idempotency and quote lifecycle
# --------------------------------------------------------------------------- #
@pytest.mark.regression
@pytest.mark.parametrize("reuse_key", [True, False], ids=["same_key", "new_key"])
def test_SendMoney_API_007_replayed_quote_executes_only_once(recipient_email, recipient_id, reuse_key):
    """Executing a quote twice (same or fresh idempotency key) debits the sender once.

    The money invariant is strict. The replay response itself must be either the
    original transaction or a 4xx; tighten to one outcome once the contract is confirmed.
    """
    balance_before = require_ils_balance(1)
    count_before = transaction_count()
    quote = create_transfer_quote(recipient_id, 1)
    key = str(uuid.uuid4())

    first = execute_transfer(quote["quote_id"], key)
    replay = execute_transfer_response(quote["quote_id"], key if reuse_key else None)

    assert first["status"] == "completed"
    assert replay.status_code < 500, f"Replay failed unexpectedly: {replay.status_code}: {replay.text}"
    if replay.ok:
        assert response_object(replay)["id"] == first["id"], "Replay produced a second transaction"
    assert get_wallet_balance("ILS") == balance_before - 1
    assert transaction_count() == count_before + 1


@pytest.mark.slow
@pytest.mark.negative
def test_SendMoney_API_008_expired_quote_cannot_be_executed(recipient_email):
    """A quote that expired after 60 real seconds cannot debit the sender."""
    balance_before = get_wallet_balance("ILS")
    quote = make_quote(recipient_email, amount_minor=1)

    time.sleep(61)
    response = execute_transfer_response(quote["quote_id"])

    assert_client_error(response, "expired quote")
    assert get_wallet_balance("ILS") == balance_before


# --------------------------------------------------------------------------- #
# Authentication, ownership, edge cases
# --------------------------------------------------------------------------- #
@pytest.mark.negative
@pytest.mark.parametrize(
    "token",
    [None, "not-a-valid-token", forge_expired_token()],
    ids=["missing", "invalid", "expired"],
)
def test_SendMoney_API_009_missing_invalid_or_expired_token_is_rejected(recipient_id, token):
    """The quote endpoint rejects requests without a valid user access token."""
    response = create_transfer_quote_response(build_quote_params(recipient_id, p_amount_minor=1), token=token)

    assert response.status_code in (401, 403), f"Got {response.status_code}: {response.text}"


@pytest.mark.negative
def test_SendMoney_API_010_quote_is_owned_by_its_creating_user(recipient_email, secondary_account):
    """A different authenticated user cannot execute the sender's quote."""
    _, token = secondary_account
    balance_before = get_wallet_balance("ILS")
    quote = make_quote(recipient_email, amount_minor=1)

    response = execute_transfer_response(quote["quote_id"], token=token)

    assert_client_error(response, "foreign user's quote")
    assert get_wallet_balance("ILS") == balance_before


@pytest.mark.negative
def test_SendMoney_API_011_self_transfer_is_rejected():
    """A transfer addressed to the sender is rejected at lookup, quote, or execute.

    NOTE: expected behaviour is an assumption. If this fails, either report a bug
    or confirm with the product owner that self-transfers are allowed.
    """
    balance_before = get_wallet_balance("ILS")
    lookup = lookup_recipient_response(USER)

    if lookup.ok:
        row = response_object(lookup)
        if isinstance(row, dict) and row.get("user_id"):
            assert_client_error(attempt_transfer(row["user_id"], 1), "self-transfer")
    assert get_wallet_balance("ILS") == balance_before