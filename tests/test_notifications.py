
import re
import pytest
from datetime import datetime
from playwright.sync_api import expect
from utilities.backend.notifications_api import get_unread_count
from utilities.backend.notifications_api import get_notifications
from utilities.backend.notifications_api import mark_notification_as_read


@pytest.mark.smoke
def test_not_001_notifications_page_loads(notifications_page):
    """Verify that the Notifications page loads with its main controls."""


    # Arrange
    notifications = notifications_page


    # Act
    notifications.wait_until_loaded()


    # Assert
    expect(notifications.page).to_have_url(
        re.compile(r"/notifications$")
    )
    expect(notifications.heading).to_be_visible()
    expect(notifications.description).to_be_visible()
    expect(notifications.all_tab).to_be_visible()
    expect(notifications.unread_tab).to_be_visible()
    expect(notifications.mark_all_button).to_be_visible()
    expect(notifications.all_tab).to_be_checked()


def test_not_002_notification_data_accuracy(notifications_page):
    """Verify that displayed notifications match the API for any account."""


    # Arrange
    notifications = notifications_page
    api_notifications = get_notifications(limit=50)


    # Act
    notifications.select_all()


    # Assert: Verify the number of displayed notifications.
    expect(notifications.notification_rows).to_have_count(
        len(api_notifications),
        timeout=15000
    )


    # Verify the empty state for accounts without notifications.
    if not api_notifications:
        expect(notifications.empty_state).to_be_visible()
        return


    # Compare each displayed notification with the API.
    for index, api_notification in enumerate(api_notifications):
        row = notifications.get_notification_row(index)


        expect(row).to_contain_text(api_notification["title"])
        expect(row).to_contain_text(api_notification["message"])


def test_not_003_notifications_chronological_order(notifications_page):
    """Verify chronological order regardless of notification count."""


    # Arrange
    notifications = notifications_page
    api_notifications = get_notifications(limit=50)


    # Convert API timestamps into datetime objects.
    timestamps = [
        datetime.fromisoformat(notification["created_at"])
        for notification in api_notifications
    ]


    # Act
    notifications.select_all()


    # Assert: Verify descending chronological order.
    assert timestamps == sorted(timestamps, reverse=True), (
        "Notifications are not ordered from newest to oldest"
    )


    # Verify that the UI displays the expected number of records.
    expect(notifications.notification_rows).to_have_count(
        len(api_notifications),
        timeout=15000
    )


    # Verify the empty state when no notifications exist.
    if not api_notifications:
        expect(notifications.empty_state).to_be_visible()
        return


    # Verify that the UI follows the API order.
    for index, notification in enumerate(api_notifications):
        row = notifications.get_notification_row(index)


        expect(row).to_contain_text(notification["message"])
        
def test_not_004_unread_notifications_filter(notifications_page):
    """Verify that the Unread filter displays only unread notifications."""


    # Arrange
    notifications = notifications_page
    unread_notifications = get_notifications(
        unread_only=True,
        limit=50
    )


    # Act
    notifications.select_unread()


    # Assert: Verify that the Unread filter is selected.
    expect(notifications.unread_tab).to_be_checked()


    # Verify that only unread notifications are displayed.
    expect(notifications.notification_rows).to_have_count(
        len(unread_notifications),
        timeout=15000
    )


    # Verify the empty state when no unread notifications exist.
    if not unread_notifications:
        expect(notifications.empty_state).to_be_visible()
        expect(
            notifications.empty_state_description
        ).to_be_visible()


    else:
        # Compare each displayed notification with the API.
        for index, notification in enumerate(unread_notifications):


            row = notifications.get_notification_row(index)


            assert notification["is_read"] is False


            expect(row).to_contain_text(
                notification["title"]
            )


            expect(row).to_contain_text(
                notification["message"]
            )


            # Verify that each unread row has a Mark read button.
            expect(
                row.get_by_role(
                    "button",
                    name="Mark read",
                    exact=True
                )
            ).to_be_visible()


def test_not_005_unread_notifications_counter(notifications_page):
    """Verify that the UI unread counter matches the API."""


    # Arrange
    notifications = notifications_page
    expected_count = get_unread_count()


    # Act
    notifications.select_all()


    # Assert: Verify the unread filter label.
    expected_label = (
        f"Unread ({expected_count})"
        if expected_count > 0
        else "Unread"
    )


    expect(notifications.unread_tab).to_have_text(
        expected_label,
        timeout=15000
    )


    # Verify the displayed unread count.
    assert notifications.get_unread_count() == expected_count, (
        "UI unread count does not match the API"
    )


    # Verify the Mark all as read button state.
    if expected_count == 0:
        expect(notifications.mark_all_button).to_be_disabled()
    else:
        expect(notifications.mark_all_button).to_be_enabled()


def test_not_006_all_notifications_filter(notifications_page):
    """Verify that switching filters restores all notifications
    without changing their read status.
    """


    # Arrange
    notifications = notifications_page


    all_notifications = get_notifications(limit=50)
    unread_notifications = get_notifications(
        unread_only=True,
        limit=50
    )


    # Save the original read status of each notification.
    original_statuses = {
        item["id"]: item["is_read"]
        for item in all_notifications
    }


    # Act: Switch to the Unread filter.
    notifications.select_unread()


    expect(notifications.unread_tab).to_be_checked()


    expect(notifications.notification_rows).to_have_count(
        len(unread_notifications),
        timeout=15000
    )


    # Act: Switch back to the All filter.
    notifications.select_all()


    # Assert: Verify that all notifications are restored.
    expect(notifications.all_tab).to_be_checked()


    expect(notifications.notification_rows).to_have_count(
        len(all_notifications),
        timeout=15000
    )


    # Verify the displayed notification content.
    for index, notification in enumerate(all_notifications):
        row = notifications.get_notification_row(index)


        expect(row).to_contain_text(notification["message"])


    # Verify that filtering did not change notification read statuses.
    updated_notifications = get_notifications(limit=50)


    updated_statuses = {
        item["id"]: item["is_read"]
        for item in updated_notifications
    }


    assert updated_statuses == original_statuses, (
        "Notification read statuses changed after filtering"
    )


def test_not_007_notification_read_status(notifications_page):
    """Verify that notification read controls match the API read status."""


    # Arrange
    notifications = notifications_page
    api_notifications = get_notifications(limit=50)


    expected_unread_count = sum(
        not item["is_read"]
        for item in api_notifications
    )


    # Act
    notifications.select_all()


    # Assert: Verify the displayed notification count.
    expect(notifications.notification_rows).to_have_count(
        len(api_notifications),
        timeout=15000
    )


    # Verify the total number of Mark read buttons.
    expect(notifications.mark_read_buttons).to_have_count(
        expected_unread_count
    )


    # Verify the read status of each notification.
    for index, notification in enumerate(api_notifications):


        row = notifications.get_notification_row(index)


        expect(row).to_contain_text(notification["message"])


        mark_read_button = row.get_by_role(
            "button",
            name="Mark read",
            exact=True
        )


        if notification["is_read"]:
            expect(mark_read_button).to_have_count(0)
        else:
            expect(mark_read_button).to_be_visible()
            expect(mark_read_button).to_be_enabled()


def test_not_008_notification_created_for_recipient_only(
    notification_test_data
):
    """Verify that only the recipient receives an accurate payment notification."""


    # Arrange
    data = notification_test_data
    transfer = data["transfer"]


    # Verify that the transfer completed successfully.
    assert transfer["status"] == "completed"


    transaction_id = transfer["id"]


    # Verify the original transfer request.
    assert transfer["sending_amount_minor"] == data["amount_minor"]
    assert transfer["sending_currency"] == data["currency"]


    # Act: Retrieve notifications for both accounts.
    sender_after = get_notifications(
        **data["sender_auth"]
    )


    recipient_after = get_notifications(
        **data["recipient_auth"]
    )


    # Identify notifications belonging to the exact transaction.
    sender_notifications = [
        item for item in sender_after
        if item["transaction_id"] == transaction_id
    ]


    recipient_notifications = [
        item for item in recipient_after
        if item["transaction_id"] == transaction_id
    ]


    # Assert: The sender must not receive a notification.
    assert len(sender_notifications) == 0, (
        "The sender received an unexpected notification"
    )


    # The recipient must receive exactly one notification.
    assert len(recipient_notifications) == 1, (
        "Expected exactly one recipient notification"
    )


    notification = recipient_notifications[0]


    # Verify that the notification is newly created.
    assert notification["id"] not in data["recipient_before"]


    # Verify notification ownership and transaction details.
    assert notification["transaction_id"] == transaction_id
    assert notification["user_id"] == transfer["recipient_user_id"]
    assert notification["kind"] == "payment_received"
    assert notification["title"] == "Payment received"
    assert notification["sender_email"].lower() == data["sender_email"].lower()


    # Verify the received amount and currency after conversion.
    assert (
        notification["amount_minor"]
        == transfer["receiving_amount_minor"]
    ), "Incorrect received amount in notification"


    assert (
        notification["currency"]
        == transfer["receiving_currency"]
    ), "Incorrect received currency in notification"


    # Verify the initial unread status.
    assert notification["is_read"] is False
    assert notification["read_at"] is None
    
def test_not_009_mark_single_notification_as_read(
    notification_test_data,
    notifications_page
):
    """Verify that marking one notification as read updates the UI and API."""


    # Arrange
    data = notification_test_data
    notifications = notifications_page


    before = get_notifications(**data["recipient_auth"])


    # Identify the notification created by the fixture.
    new_notifications = [
        item for item in before
        if item["id"] not in data["recipient_before"]
    ]


    assert len(new_notifications) == 1, (
        "Expected exactly one new notification"
    )


    target = new_notifications[0]


    assert target["is_read"] is False


    unread_before = get_unread_count(
        **data["recipient_auth"]
    )


    # Save the original read status of all notifications.
    original_statuses = {
        item["id"]: item["is_read"]
        for item in before
    }


    notifications.select_all()


    expect(notifications.notification_rows).to_have_count(
        len(before),
        timeout=15000
    )


    # Locate the newly created notification by its API position.
    target_index = next(
        index for index, item in enumerate(before)
        if item["id"] == target["id"]
    )


    row = notifications.get_notification_row(target_index)


    expect(row).to_contain_text(target["message"])


    mark_read_button = row.get_by_role(
        "button",
        name="Mark read",
        exact=True
    )


    # Act
    expect(mark_read_button).to_be_enabled()
    mark_read_button.click()


    # Assert: Verify the updated UI state.
    expect(mark_read_button).to_have_count(0)


    expected_count = unread_before - 1


    expected_label = (
        f"Unread ({expected_count})"
        if expected_count > 0
        else "Unread"
    )


    expect(notifications.unread_tab).to_have_text(
        expected_label,
        timeout=15000
    )


    # Verify that the notification remains in the All filter.
    expect(notifications.notification_rows).to_have_count(
        len(before)
    )


    # Verify the updated notification in the API.
    after = get_notifications(**data["recipient_auth"])


    updated = next(
        item for item in after
        if item["id"] == target["id"]
    )


    assert updated["is_read"] is True
    assert updated["read_at"] is not None


    # Verify that no other notification changed its read status.
    original_statuses[target["id"]] = True


    updated_statuses = {
        item["id"]: item["is_read"]
        for item in after
    }


    assert updated_statuses == original_statuses, (
        "Unexpected changes to other notifications"
    )


    # Verify the unread counter in the API.
    assert get_unread_count(
        **data["recipient_auth"]
    ) == expected_count


def test_not_010_mark_all_notifications_as_read(
    notification_test_data,
    notifications_page
):
    """Verify that marking all notifications as read updates the UI and API."""


    # Arrange
    data = notification_test_data
    notifications = notifications_page


    before = get_notifications(**data["recipient_auth"])


    unread_before = get_unread_count(
        **data["recipient_auth"]
    )


    assert unread_before > 0, (
        "The fixture should create an unread notification"
    )


    original_ids = {
        item["id"] for item in before
    }


    notifications.select_all()


    expect(notifications.notification_rows).to_have_count(
        len(before),
        timeout=15000
    )


    # Act
    notifications.mark_all_as_read()


    # Assert: Verify the updated UI controls.
    expect(notifications.unread_tab).to_have_text(
        "Unread",
        timeout=15000
    )


    expect(notifications.mark_all_button).to_be_disabled()


    expect(notifications.mark_read_buttons).to_have_count(0)


    # Verify that no notifications were removed.
    expect(notifications.notification_rows).to_have_count(
        len(before)
    )


    # Verify the updated API data.
    after = get_notifications(**data["recipient_auth"])


    updated_ids = {
        item["id"] for item in after
    }


    assert updated_ids == original_ids, (
        "Notifications were added or removed unexpectedly"
    )


    for notification in after:
        assert notification["is_read"] is True
        assert notification["read_at"] is not None


    assert get_unread_count(
        **data["recipient_auth"]
    ) == 0


    # Verify the empty Unread filter.
    notifications.select_unread()


    expect(notifications.unread_tab).to_be_checked()
    expect(notifications.notification_rows).to_have_count(0)
    expect(notifications.empty_state).to_be_visible()
    expect(
        notifications.empty_state_description
    ).to_be_visible()


def test_not_011_read_status_persistence_after_refresh(
    notification_test_data,
    notifications_page
):
    """Verify that notification read status persists after page refresh."""


    # Arrange
    data = notification_test_data
    notifications = notifications_page


    before = get_notifications(**data["recipient_auth"])


    new_notifications = [
        item for item in before
        if item["id"] not in data["recipient_before"]
    ]


    assert len(new_notifications) == 1


    target = new_notifications[0]


    assert target["is_read"] is False


    unread_before = get_unread_count(
        **data["recipient_auth"]
    )


    target_index = next(
        index for index, item in enumerate(before)
        if item["id"] == target["id"]
    )


    notifications.select_all()


    row = notifications.get_notification_row(target_index)


    expect(row).to_contain_text(target["message"])


    mark_read_button = row.get_by_role(
        "button",
        name="Mark read",
        exact=True
    )


    # Act: Mark the notification as read.
    expect(mark_read_button).to_be_enabled()
    mark_read_button.click()


    expect(mark_read_button).to_have_count(0)


    expected_count = unread_before - 1


    expected_label = (
        f"Unread ({expected_count})"
        if expected_count > 0
        else "Unread"
    )


    expect(notifications.unread_tab).to_have_text(
        expected_label
    )


    # Capture the saved read timestamp before refreshing.
    saved = next(
        item for item in get_notifications(
            **data["recipient_auth"]
        )
        if item["id"] == target["id"]
    )


    assert saved["is_read"] is True
    assert saved["read_at"] is not None


    # Refresh the page.
    notifications.page.reload()
    notifications.wait_until_loaded()
    notifications.select_all()


    # Assert: Retrieve the persisted notification data.
    after = get_notifications(**data["recipient_auth"])


    updated = next(
        item for item in after
        if item["id"] == target["id"]
    )


    assert updated["is_read"] is True
    assert updated["read_at"] == saved["read_at"]


    # Locate the notification again after refreshing.
    updated_index = next(
        index for index, item in enumerate(after)
        if item["id"] == target["id"]
    )


    updated_row = notifications.get_notification_row(
        updated_index
    )


    expect(updated_row).to_contain_text(target["message"])


    # Verify that the Mark read button does not reappear.
    expect(
        updated_row.get_by_role(
            "button",
            name="Mark read",
            exact=True
        )
    ).to_have_count(0)


    # Verify that the unread counter remains unchanged.
    expect(notifications.unread_tab).to_have_text(
        expected_label,
        timeout=15000
    )


    assert get_unread_count(
        **data["recipient_auth"]
    ) == expected_count


def test_not_012_sidebar_notification_badge(notifications_page):
    """Verify that the sidebar unread badge matches the API count."""


    # Arrange
    notifications = notifications_page
    expected_count = get_unread_count()


    # Build the expected accessible name dynamically.
    expected_name = (
        f"Notifications {expected_count} unread"
        if expected_count > 0
        else "Notifications"
    )


    # Assert: Verify the sidebar link and its unread count.
    expect(
        notifications.sidebar_notification_link
    ).to_be_visible()


    expect(
        notifications.sidebar_notification_link
    ).to_have_accessible_name(
        expected_name,
        timeout=15000
    )


def test_not_013_notification_removed_from_unread_filter(
    notification_test_data,
    notifications_page
):
    """Verify that a read notification disappears only from the Unread filter."""


    # Arrange
    data = notification_test_data
    notifications = notifications_page


    before = get_notifications(**data["recipient_auth"])


    unread_before = get_notifications(
        unread_only=True,
        **data["recipient_auth"]
    )


    # Identify the notification created by the fixture.
    new_notifications = [
        item for item in unread_before
        if item["id"] not in data["recipient_before"]
    ]


    assert len(new_notifications) == 1


    target = new_notifications[0]


    target_index = next(
        index for index, item in enumerate(unread_before)
        if item["id"] == target["id"]
    )


    notifications.select_unread()


    expect(notifications.notification_rows).to_have_count(
        len(unread_before),
        timeout=15000
    )


    row = notifications.get_notification_row(target_index)


    expect(row).to_contain_text(target["message"])


    unread_count_before = get_unread_count(
        **data["recipient_auth"]
    )


    expected_count = unread_count_before - 1


    expected_label = (
        f"Unread ({expected_count})"
        if expected_count > 0
        else "Unread"
    )


    # Act: Mark the notification as read.
    mark_read_button = row.get_by_role(
        "button",
        name="Mark read",
        exact=True
    )


    expect(mark_read_button).to_be_enabled()
    mark_read_button.click()


    # Wait for the UI to reflect the completed update.
    expect(notifications.unread_tab).to_have_text(
        expected_label,
        timeout=15000
    )


    expect(notifications.unread_tab).to_be_checked()


    # Retrieve the updated unread records after UI synchronization.
    unread_after = get_notifications(
        unread_only=True,
        **data["recipient_auth"]
    )


    expected_unread_ids = {
        item["id"] for item in unread_before
        if item["id"] != target["id"]
    }


    actual_unread_ids = {
        item["id"] for item in unread_after
    }


    # Verify that the selected notification is no longer unread.
    assert target["id"] not in actual_unread_ids


    # Verify that other unread notifications were not affected.
    assert expected_unread_ids.issubset(actual_unread_ids)


    assert get_unread_count(
        **data["recipient_auth"]
    ) == expected_count


    # Verify the filtered UI records against the API.
    expect(notifications.notification_rows).to_have_count(
        len(unread_after),
        timeout=15000
    )


    for index, item in enumerate(unread_after):
        expect(
            notifications.get_notification_row(index)
        ).to_contain_text(item["message"])


    # Verify the empty state when no unread notifications remain.
    if not unread_after:
        expect(notifications.empty_state).to_be_visible()


    # Switch back to All.
    notifications.select_all()


    after = get_notifications(**data["recipient_auth"])


    # Verify that no notifications were deleted.
    assert {item["id"] for item in after} == {
        item["id"] for item in before
    }


    updated = next(
        item for item in after
        if item["id"] == target["id"]
    )


    # Verify the persisted read status.
    assert updated["is_read"] is True
    assert updated["read_at"] is not None


    updated_index = next(
        index for index, item in enumerate(after)
        if item["id"] == target["id"]
    )


    expect(notifications.notification_rows).to_have_count(
        len(after)
    )


    updated_row = notifications.get_notification_row(
        updated_index
    )


    expect(updated_row).to_contain_text(target["message"])


    expect(
        updated_row.get_by_role(
            "button",
            name="Mark read",
            exact=True
        )
    ).to_have_count(0)


def test_not_014_sidebar_badge_updates_after_reading(
    notification_test_data,
    notifications_page
):
    """Verify that the sidebar unread badge updates without page refresh."""


    # Arrange
    data = notification_test_data
    notifications = notifications_page


    before = get_notifications(**data["recipient_auth"])


    # Identify the notification created by the fixture.
    new_notifications = [
        item for item in before
        if item["id"] not in data["recipient_before"]
    ]


    assert len(new_notifications) == 1


    target = new_notifications[0]


    assert target["is_read"] is False


    unread_before = get_unread_count(
        **data["recipient_auth"]
    )


    assert unread_before > 0


    notifications.select_all()


    # Verify the sidebar accessible name before the update.
    expect(
        notifications.sidebar_notification_link
    ).to_have_accessible_name(
        f"Notifications {unread_before} unread",
        timeout=15000
    )


    # Locate the specific notification.
    target_index = next(
        index for index, item in enumerate(before)
        if item["id"] == target["id"]
    )


    row = notifications.get_notification_row(target_index)


    expect(row).to_contain_text(target["message"])


    mark_read_button = row.get_by_role(
        "button",
        name="Mark read",
        exact=True
    )


    # Act: Mark the notification as read.
    expect(mark_read_button).to_be_enabled()
    mark_read_button.click()


    expected_count = unread_before - 1


    # Build the expected sidebar accessible name dynamically.
    expected_sidebar_name = (
        f"Notifications {expected_count} unread"
        if expected_count > 0
        else "Notifications"
    )


    # Verify that the sidebar updates without refreshing.
    expect(
        notifications.sidebar_notification_link
    ).to_have_accessible_name(
        expected_sidebar_name,
        timeout=15000
    )


    # Verify that the page counter matches the sidebar.
    expected_label = (
        f"Unread ({expected_count})"
        if expected_count > 0
        else "Unread"
    )


    expect(notifications.unread_tab).to_have_text(
        expected_label,
        timeout=15000
    )


    # Verify that the notification was marked as read.
    expect(mark_read_button).to_have_count(0)


    # Verify synchronization with the backend.
    assert get_unread_count(
        **data["recipient_auth"]
    ) == expected_count


def test_not_015_mark_notification_as_read_idempotency(
    notification_test_data
):
    """Verify that repeated read requests do not modify an already read notification."""


    # Arrange
    data = notification_test_data
    auth = data["recipient_auth"]


    before = get_notifications(**auth)


    # Identify the notification created by the fixture.
    new_notifications = [
        item for item in before
        if item["id"] not in data["recipient_before"]
    ]


    assert len(new_notifications) == 1


    target = new_notifications[0]
    notification_id = target["id"]


    assert target["is_read"] is False
    assert target["read_at"] is None


    unread_before = get_unread_count(**auth)


    # Act: Mark the notification as read for the first time.
    first_result = mark_notification_as_read(
        notification_id,
        **auth
    )


    assert first_result == 1


    after_first = get_notifications(**auth)


    first_updated = next(
        item for item in after_first
        if item["id"] == notification_id
    )


    assert first_updated["is_read"] is True
    assert first_updated["read_at"] is not None


    expected_count = unread_before - 1


    assert get_unread_count(**auth) == expected_count


    # Act: Repeat the same read request.
    second_result = mark_notification_as_read(
        notification_id,
        **auth
    )


    # Assert: No additional notification should be updated.
    assert second_result == 0, (
        "An already read notification was updated again"
    )


    after_second = get_notifications(**auth)


    second_updated = next(
        item for item in after_second
        if item["id"] == notification_id
    )


    # Verify that the original read timestamp is preserved.
    assert second_updated["is_read"] is True


    assert second_updated["read_at"] == first_updated["read_at"], (
        "The original read timestamp was modified"
    )


    # Verify that the unread counter did not decrease again.
    assert get_unread_count(**auth) == expected_count


    # Verify that the repeated request did not modify other records.
    assert {
        item["id"]: item for item in after_first
    } == {
        item["id"]: item for item in after_second
    }, "Unexpected notification data changes"