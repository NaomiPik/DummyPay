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




def add_bank_account(account_holder_name, bank_name, country, currency, account_identifier):
    headers = _get_auth_headers()


    payload = {
        "accountHolderName": account_holder_name,
        "bankName": bank_name,
        "country": country,
        "currency": currency,
        "accountIdentifier": account_identifier
    }


    response = requests.post(
        f"{SUPABASE_URL}/functions/v1/add-bank-account",
        headers=headers,
        json=payload
    )


    response.raise_for_status()


    return response.json()["account"]
def delete_bank_account(bank_account_id):
    headers = _get_auth_headers()


    response = requests.delete(
        f"{SUPABASE_URL}/rest/v1/bank_accounts",
        headers={**headers, "Prefer": "return=representation"},
        params={"id": f"eq.{bank_account_id}"}
    )


    response.raise_for_status()


    return response.json()




def get_bank_account(bank_account_id):
    headers = _get_auth_headers()


    response = requests.get(
        f"{SUPABASE_URL}/rest/v1/bank_accounts",
        headers=headers,
        params={
            "id": f"eq.{bank_account_id}",
            "select": "*"
        }
    )


    response.raise_for_status()


    return response.json()




def send_bank_account_validation_request(payload):
    headers = _get_auth_headers()


    response = requests.post(
        f"{SUPABASE_URL}/functions/v1/add-bank-account",
        headers=headers,
        json=payload
    )
    return response