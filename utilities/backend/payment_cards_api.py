import requests


from config import SUPABASE_URL, USER, PASSWORD
from utils.supabase import get_session, HEADERS




def _get_auth_headers():
    session = get_session(USER, PASSWORD)
    access_token = session["access_token"]


    return {
        **HEADERS,
        "Authorization": f"Bearer {access_token}"
    }




def add_payment_card(cardholder_name, card_number, expiry, cvv):




    headers = _get_auth_headers()


    payload = {
        "cardholderName": cardholder_name,
        "cardNumber": card_number,
        "expiry": expiry,
        "cvv": cvv
    }


    response = requests.post(
        f"{SUPABASE_URL}/functions/v1/add-payment-card",
        headers=headers,
        json=payload
    )


    response.raise_for_status()


    return response.json()["card"]




def delete_payment_card(card_id):


    headers = _get_auth_headers()


    response = requests.delete(
        f"{SUPABASE_URL}/rest/v1/payment_cards",
        headers={**headers, "Prefer": "return=representation"},
        params={"id": f"eq.{card_id}"}
    )


    response.raise_for_status()


    return response.json()




def get_payment_card(card_id):


    headers = _get_auth_headers()


    response = requests.get(
        f"{SUPABASE_URL}/rest/v1/payment_cards",
        headers=headers,
        params={"id": f"eq.{card_id}"}
    )


    response.raise_for_status()


    return response.json()




def send_payment_card_validation_request(payload):


    headers = _get_auth_headers()


    response = requests.post(
        f"{SUPABASE_URL}/functions/v1/add-payment-card",
        headers=headers,
        json=payload
    )
    return response