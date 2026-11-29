from utilities.backend.backend_base import rpc
from utilities.consts import FUNCTIONS

__all__ = ["get_wallet_summary"]


def get_wallet_summary():
    return rpc(FUNCTIONS.WALLET_SUMMARY)
