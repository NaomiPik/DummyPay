



from utilities.backend.backend_base import rpc, table
from utilities.consts import TABLES, FUNCTIONS




__all__ = [
    "get_notifications",
    "get_unread_notification_ids",
    "get_unread_count",
    "mark_notification_as_read",
    "mark_all_notifications_as_read",
]




def get_notifications(
    unread_only: bool = False,
    limit: int = 50,
    *,
    email=None,
    password=None
) -> list[dict]:
    """Retrieve notifications ordered from newest to oldest."""


    params = {
        "select": "*",
        "order": "created_at.desc",
        "limit": limit,
    }


    # Apply the unread filter when requested.
    if unread_only:
        params["is_read"] = "eq.false"


    return table(
        TABLES.NOTIFICATIONS,
        params,
        email=email,
        password=password
    ).json()




def get_unread_notification_ids(
    *,
    email=None,
    password=None
) -> list[str]:
    """Retrieve unread notification IDs for the selected account."""


    response = table(
        TABLES.NOTIFICATIONS,
        {
            "select": "id",
            "is_read": "eq.false",
        },
        email=email,
        password=password
    )


    return [
        notification["id"]
        for notification in response.json()
    ]




def get_unread_count(
    *,
    email=None,
    password=None
) -> int:
    """Return the number of unread notifications retrieved."""


    return len(
        get_unread_notification_ids(
            email=email,
            password=password
        )
    )




def mark_notification_as_read(
    notification_id: str,
    *,
    email=None,
    password=None
) -> int:
    """Mark a specific notification as read."""


    return rpc(
        FUNCTIONS.MARK_NOTIFICATIONS_READ,
        {"p_ids": [notification_id]},
        email=email,
        password=password
    )




def mark_all_notifications_as_read(
    *,
    email=None,
    password=None
) -> int:
    """Mark all notifications of the selected account as read."""


    return rpc(
        FUNCTIONS.MARK_NOTIFICATIONS_READ,
        {},
        email=email,
        password=password
    )