from decimal import Decimal


from utilities.backend.backend_base import rpc, table
from utilities.consts import FUNCTIONS, TABLES




__all__ = [
    "preview_conversion",
    "get_exchange_rates",
    "get_exchange_rate",
]


def preview_conversion(
    amount_minor: int,
    from_currency: str,
    to_currency: str,
    *,
    email=None,
    password=None
) -> dict:
    """Retrieve a conversion preview without modifying wallet balances."""


    # Build the conversion request using minor currency units.
    params = {
        "p_amount_minor": amount_minor,
        "p_from": from_currency,
        "p_to": to_currency,
        "p_side": "send",
    }


    # Execute the conversion preview RPC.
    response = rpc(
        FUNCTIONS.PREVIEW_CONVERSION,
        params,
        email=email,
        password=password
    )


    # Validate the response structure.
    assert isinstance(response, list), (
        "Expected a list from preview_conversion"
    )


    assert len(response) == 1, (
        "Expected exactly one conversion preview"
    )


    # Return the conversion record.
    return response[0]


def get_exchange_rates(
    *,
    email=None,
    password=None
) -> list[dict]:
    """Retrieve all available exchange rates from the backend."""


    # Retrieve exchange rate records.
    response = table(
        TABLES.FX_CROSS_RATES,
        {
            "select": (
                "from_currency,to_currency,rate,"
                "provider_updated_at,fetched_at,provider"
            )
        },
        email=email,
        password=password
    )


    return response.json(parse_float=Decimal)




def get_exchange_rate(
    from_currency: str,
    to_currency: str,
    *,
    email=None,
    password=None
) -> Decimal:
    """Retrieve the exchange rate for a specific currency pair."""


    # Conversion between identical currencies has a rate of one.
    if from_currency == to_currency:
        return Decimal("1")


    # Retrieve the requested currency pair.
    response = table(
        TABLES.FX_CROSS_RATES,
        {
            "select": "rate",
            "from_currency": f"eq.{from_currency}",
            "to_currency": f"eq.{to_currency}",
        },
        email=email,
        password=password
    )


    rates = response.json(parse_float=Decimal)


    # Verify that exactly one exchange rate exists.
    assert len(rates) == 1, (
        f"Expected one exchange rate for "
        f"{from_currency} -> {to_currency}, "
        f"got {len(rates)}"
    )


    return Decimal(str(rates[0]["rate"]))