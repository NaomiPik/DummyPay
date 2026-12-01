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