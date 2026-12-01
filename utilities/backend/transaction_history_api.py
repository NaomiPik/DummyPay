from utilities.consts import FUNCTIONS
from utilities.backend.backend_base import rpc




__all__ = ["get_transaction_history"]




def get_transaction_history(
    direction: str | None = None,
    currency: str | None = None,
    from_date: str | None = None,
    to_date: str | None = None,
    limit: int = 20,
    offset: int = 0,
    *,
    email: str | None = None,
    password: str | None = None,
) -> list[dict]:
    """
    Retrieve transaction history for an authenticated account
    with optional filters and pagination.
    """


    # Define pagination parameters.
    params = {
        "p_limit": limit,
        "p_offset": offset,
    }


    # Define optional transaction filters.
    filters = {
        "p_direction": direction,
        "p_currency": currency,
        "p_from": from_date,
        "p_to": to_date,
    }


    # Include only filters that were provided.
    params.update({
        key: value
        for key, value in filters.items()
        if value is not None
    })


    # Retrieve transactions for the selected account.
    return rpc(
        FUNCTIONS.LIST_MY_TRANSACTIONS,
        params,
        email=email,
        password=password,
    )  