# from utilities.backend.backend_base import rpc
# from utilities.consts import FUNCTIONS

# __all__ = ["get_wallet_summary"]


# def get_wallet_summary():
#     return rpc(FUNCTIONS.WALLET_SUMMARY)


from utilities.backend.backend_base import rpc, table
from utilities.consts import FUNCTIONS, TABLES




__all__ = [
    "get_wallet_summary",
    "get_all_wallets",
    "get_available_transfer_currency",
]




def get_wallet_summary(*, email=None, password=None):
    """Retrieve the wallet summary for the selected account."""


    return rpc(
        FUNCTIONS.WALLET_SUMMARY,
        email=email,
        password=password
    )




def get_all_wallets(*, email=None, password=None):
    """Retrieve individual wallets for the selected account."""


    # Retrieve wallet records using the authenticated session.
    response = table(
        TABLES.WALLETS,
        {"select": "*"},
        email=email,
        password=password
    )


    return response.json()
def get_available_transfer_currency(
    recipient_email,
    recipient_password,
    amount_minor=100,
    *,
    email=None,
    password=None
) -> str | None:
    """Find a shared currency with sufficient sender balance."""


    # Retrieve sender wallets.
    sender_wallets = get_all_wallets(
        email=email,
        password=password
    )


    # Retrieve recipient wallets.
    recipient_wallets = get_all_wallets(
        email=recipient_email,
        password=recipient_password
    )


    # Identify currencies supported by the recipient.
    recipient_currencies = {
        wallet["currency"]
        for wallet in recipient_wallets
    }


    # Find shared currencies with sufficient sender balance.
    available_wallets = [
        wallet
        for wallet in sender_wallets
        if wallet["currency"] in recipient_currencies
        and wallet["balance_minor"] >= amount_minor
    ]


    # Return None when no eligible wallet exists.
    if not available_wallets:
        return None


    # Select an eligible wallet deterministically.
    return sorted(
        available_wallets,
        key=lambda wallet: wallet["currency"]
    )[0]["currency"]