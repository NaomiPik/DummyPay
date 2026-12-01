# import uuid

# from config import RECIPIENT_EMAIL
# from utilities.backend.backend_base import rpc
# from utilities.consts import CURENCY, FUNCTIONS

# __all__ = ["send_funds"]


# def send_funds(user_mail, amount=10, currency=CURENCY.USD):
#     """Send `amount` (in minor units, 1000 = 10.00) to `user_mail`; return the transaction."""
#     recipient = rpc(FUNCTIONS.LOOKUP_RECEPIENT, {"p_email": user_mail})
#     quote = rpc(FUNCTIONS.CREATE_TRANSFER_QUOTE, {
#         "p_recipient_id": recipient[0].get("user_id"),
#         "p_sending_currency": currency,         # ILS | USD | EUR | GBP
#         "p_amount_minor": amount,               # 1000 = 10.00
#         "p_input_side": "send",                 # send | receive
#     })
#     response = rpc(FUNCTIONS.EXECUTE_TRANSFER, {
#         "p_quote_id": quote.get("quote_id"),
#         "p_idempotency_key": str(uuid.uuid4()),
#     })
#     return response


# if __name__ == "__main__":
#     print(send_funds(RECIPIENT_EMAIL))


import uuid


from utilities.backend.backend_base import rpc
from utilities.consts import CURENCY, FUNCTIONS


__all__ = ["send_funds"]






def send_funds(
    user_mail,
    amount=10,
    currency=CURENCY.USD,
    *,
    email=None,
    password=None
):
    """Create and execute a transfer using the default or specified test account."""


    auth = {
        "email": email,
        "password": password
    }


    recipient = rpc(
        FUNCTIONS.LOOKUP_RECEPIENT,
        {"p_email": user_mail},
        **auth
    )


    quote = rpc(
        FUNCTIONS.CREATE_TRANSFER_QUOTE,
        {
            "p_recipient_id": recipient[0].get("user_id"),
            "p_sending_currency": currency,
            "p_amount_minor": amount,
            "p_input_side": "send",
        },
        **auth
    )


    response = rpc(
        FUNCTIONS.EXECUTE_TRANSFER,
        {
            "p_quote_id": quote.get("quote_id"),
            "p_idempotency_key": str(uuid.uuid4()),
        },
        **auth
    )


    return response