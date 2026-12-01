# from enum import StrEnum

# CONSTS: dict[str, str] = {
#     "alertMessage": "Incorrect email or password."
# }

# class CURENCY(StrEnum):
#     USD = 'USD'
#     ILS = 'ILS'
#     GBP = 'GBP'
#     EUR = 'EUR'

# class TABLES(StrEnum):
#     WALLETS = 'wallets'

# class FUNCTIONS(StrEnum):
#     LOOKUP_RECEPIENT = "lookup_recipient"
#     CREATE_TRANSFER_QUOTE = "create_transfer_quote"
#     WALLET_SUMMARY = "get_wallet_summary"
#     EXECUTE_TRANSFER= "execute_transfer"

# CURRENCY_SYMBOLS = {"ILS": "₪", "EUR": "€", "USD": "$", "GBP": "£"}


from enum import StrEnum


CONSTS: dict[str, str] = {
    "alertMessage": "Incorrect email or password."
}


class CURENCY(StrEnum):
    """Supported application currencies."""

    USD = "USD"
    ILS = "ILS"
    GBP = "GBP"
    EUR = "EUR"


CURRENCY_SYMBOLS = {
    "ILS": "₪",
    "EUR": "€",
    "USD": "$",
    "GBP": "£",
}


class TABLES(StrEnum):
    """Available backend database tables."""

    WALLETS = "wallets"
    NOTIFICATIONS = "notifications"

    # Exchange rate records.
    FX_CROSS_RATES = "fx_cross_rates"


class FUNCTIONS(StrEnum):
    """Available backend RPC functions."""

    LOOKUP_RECEPIENT = "lookup_recipient"
    CREATE_TRANSFER_QUOTE = "create_transfer_quote"
    WALLET_SUMMARY = "get_wallet_summary"
    EXECUTE_TRANSFER = "execute_transfer"
    LIST_MY_TRANSACTIONS = "list_my_transactions"
    MARK_NOTIFICATIONS_READ = "mark_notifications_read"

    # Currency conversion preview.
    PREVIEW_CONVERSION = "preview_conversion"
