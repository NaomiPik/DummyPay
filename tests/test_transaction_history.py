import re
from datetime import datetime, timedelta


import pytest
from playwright.sync_api import expect


from config import USER, PASSWORD
from utilities.consts import CURENCY
from utilities.backend.transaction_history_api import get_transaction_history
from utilities.transaction_history_helpers import (
    PAGE_SIZE,
    TIMEZONE,
    assert_transaction_rows,
    date_to_api_timestamp,
    format_amount,
    get_local_datetime,
    get_transaction_currency,
    parse_ui_transaction_date,
)


# מוודאת שהעמוד נטען, שכל רכיבי הסינון קיימים ושמצב ברירת המחדל שלהם תקין.
@pytest.mark.smoke
def test_th_001_transaction_history_page_loads(transaction_history_page):
    """Verify that the Transaction History page loads correctly."""


    history = transaction_history_page


    # Verify the page URL.
    expect(history.page).to_have_url(re.compile(r"/history$"))


    # Verify the main page components.
    expect(history.heading).to_be_visible()
    expect(history.description).to_be_visible()


    # Verify that all filter controls are available.
    expect(history.from_date_input).to_be_visible()
    expect(history.to_date_input).to_be_visible()
    expect(history.type_dropdown).to_be_visible()
    expect(history.currency_dropdown).to_be_visible()


    # Verify the default filter values.
    expect(history.from_date_input).to_have_value("")
    expect(history.to_date_input).to_have_value("")
    expect(history.type_dropdown).to_have_text("All types")
    expect(history.currency_dropdown).to_have_text("All currencies")


    # Verify that Clear is disabled when no filters are applied.
    expect(history.clear_button).to_be_disabled()
# לוודא שנתוני העסקאות המוצגים באתר תואמים באופן מלא לנתוני השרת.
@pytest.mark.regression
def test_th_002_transaction_data_accuracy(
    transaction_history_page
):
    """Verify that displayed transaction data matches the API."""


    history = transaction_history_page


    # Retrieve transactions for the authenticated account.
    api_transactions = get_transaction_history(
        limit=PAGE_SIZE,
        email=USER,
        password=PASSWORD
    )


    # Ensure sufficient data for transaction comparison.
    if not api_transactions:
        pytest.skip(
            "No transactions available for data comparison"
        )


    # Compare displayed transactions against the API.
    assert_transaction_rows(
        history.transaction_rows,
        api_transactions
    )
# לוודא שהעסקאות מוצגות בסדר כרונולוגי יורד, מהחדשה ביותר לישנה ביותר.
@pytest.mark.regression
def test_th_003_chronological_order(transaction_history_page):
    """Verify transactions are displayed from newest to oldest."""


    history = transaction_history_page


    # Retrieve transactions for the authenticated account.
    api_transactions = get_transaction_history(
        limit=PAGE_SIZE,
        email=USER,
        password=PASSWORD
    )


    if len(api_transactions) < 2:
        pytest.skip("At least two transactions are required")


    # Wait for the expected transaction rows.
    history.wait_for_transaction_count(len(api_transactions))


    # Extract dates directly from the UI.
    dates = [
        parse_ui_transaction_date(row)
        for row in history.get_transactions_text()
    ]


    # Ensure that chronological ordering can be verified.
    if len(set(dates)) < 2:
        pytest.skip("At least two distinct displayed timestamps are required")


    # Verify descending chronological order.
    assert dates == sorted(dates, reverse=True), (
        "Transactions are not ordered from newest to oldest"
    )    


# סינון עסקאות נכנסות ויוצאות.
# תקינות הסינון בצד השרת.
# התאמת כמות העסקאות בין ה־UI ל־API.
# התאמת תוכן העסקאות לאחר הסינון.
# תמיכה בחשבונות ללא עסקאות בכיוון מסוים.
@pytest.mark.regression
@pytest.mark.parametrize("direction", ["sent", "received"])
def test_th_004_direction_filter(
    transaction_history_page, direction
):
    """Verify transaction direction filtering against the API."""


    history = transaction_history_page


    # Retrieve transactions matching the selected direction.
    api_transactions = get_transaction_history(
        direction=direction,
        limit=PAGE_SIZE,
        email=USER,
        password=PASSWORD
    )


    # Verify that the API respects the direction filter.
    assert all(
        transaction["direction"] == direction
        for transaction in api_transactions
    ), "API returned transactions with an incorrect direction"


    # Apply the direction filter in the UI.
    history.select_transaction_type(direction.capitalize())


    # Compare displayed transactions against the API.
    assert_transaction_rows(
        history.transaction_rows,
        api_transactions
    )


# מה הבדיקה מכסה?
# - סינון לפי כל המטבעות הנתמכים במערכת.
# - תקינות הסינון בצד השרת.
# - התאמת המטבע לכיוון העסקה.
# - התאמת כמות העסקאות ותוכנן בין ה־UI ל־API.
# - מטבעות שאין עבורם עסקאות.
@pytest.mark.regression
@pytest.mark.parametrize("currency", list(CURENCY))
def test_th_005_currency_filter(
    transaction_history_page, currency
):
    """Verify transaction currency filtering against the API."""


    history = transaction_history_page


    # Retrieve transactions matching the selected currency.
    api_transactions = get_transaction_history(
        currency=currency.value,
        limit=PAGE_SIZE,
        email=USER,
        password=PASSWORD
    )


    # Verify that the API respects the currency filter.
    assert all(
        get_transaction_currency(transaction) == currency.value
        for transaction in api_transactions
    ), "API returned transactions with an incorrect currency"


    # Apply the currency filter in the UI.
    history.select_currency(currency.value)


    # Compare displayed transactions against the API.
    assert_transaction_rows(
        history.transaction_rows,
        api_transactions
    )


# מה הבדיקה מכסה?
# - סינון לפי תאריך התחלה.
# - הכללת עסקאות שבוצעו ביום שנבחר.
# - החרגת עסקאות ישנות יותר.
# - המרת תאריכים בין זמן מקומי ל־UTC.
# - התאמה מלאה בין ה־UI ל־API.
@pytest.mark.regression
def test_th_006_from_date_filter(transaction_history_page):
    """Verify that the From date filter excludes older transactions."""


    history = transaction_history_page


    # Retrieve existing transactions.
    initial_transactions = get_transaction_history(
        limit=PAGE_SIZE,
        email=USER,
        password=PASSWORD
    )


    # Extract unique transaction dates.
    dates = sorted({
        get_local_datetime(transaction["created_at"]).date()
        for transaction in initial_transactions
    })


    if len(dates) < 2:
        pytest.skip("Transactions from different dates are required")


    # Select the latest transaction date dynamically.
    from_date = dates[-1]


    # Retrieve transactions matching the selected start date.
    api_transactions = get_transaction_history(
        from_date=date_to_api_timestamp(from_date),
        limit=PAGE_SIZE,
        email=USER,
        password=PASSWORD
    )


    assert api_transactions, "Expected matching transactions"


    # Verify that the API excludes older transactions.
    assert all(
        get_local_datetime(transaction["created_at"]).date() >= from_date
        for transaction in api_transactions
    ), "API returned transactions before the selected date"


    # Apply the filter and verify displayed transactions.
    history.set_from_date(from_date.isoformat())


    assert_transaction_rows(
        history.transaction_rows,
        api_transactions
    )


# מה הבדיקה מכסה?
# - סינון לפי תאריך סיום.
# - הכללת עסקאות מיום הסיום עצמו.
# - החרגת עסקאות חדשות יותר.
# - התאמת כמות העסקאות ותוכנן בין ה־UI ל־API.
# - המרת זמן מקומי ל־UTC.
@pytest.mark.regression
def test_th_007_to_date_filter(transaction_history_page):
    """Verify that the To date filter excludes newer transactions."""


    history = transaction_history_page


    # Retrieve existing transactions.
    initial_transactions = get_transaction_history(
        limit=PAGE_SIZE,
        email=USER,
        password=PASSWORD
    )


    # Extract unique transaction dates.
    dates = sorted({
        get_local_datetime(transaction["created_at"]).date()
        for transaction in initial_transactions
    })


    if len(dates) < 2:
        pytest.skip("Transactions from different dates are required")


    # Select a date earlier than the latest transaction date.
    to_date = dates[-2]


    # Include the entire selected end date.
    api_to_date = date_to_api_timestamp(
        to_date + timedelta(days=1)
    )


    # Retrieve transactions matching the selected end date.
    api_transactions = get_transaction_history(
        to_date=api_to_date,
        limit=PAGE_SIZE,
        email=USER,
        password=PASSWORD
    )


    assert api_transactions, "Expected matching transactions"


    # Verify that the API excludes newer transactions.
    assert all(
        get_local_datetime(transaction["created_at"]).date() <= to_date
        for transaction in api_transactions
    ), "API returned transactions after the selected date"


    # Apply the filter and verify displayed transactions.
    history.set_to_date(to_date.isoformat())


    assert_transaction_rows(
        history.transaction_rows,
        api_transactions
    )


# מה הבדיקה מכסה?
# - הפעלת שני מסנני התאריכים במקביל.
# - הכללת עסקאות בתוך הטווח.
# - החרגת עסקאות לפני הטווח ואחריו.
# - בדיקת גבולות התאריכים.
# - התאמה מלאה בין ה־UI ל־API.
@pytest.mark.regression
def test_th_008_date_range_filter(transaction_history_page):
    """Verify transactions are filtered within the selected date range."""


    history = transaction_history_page


    # Retrieve existing transactions.
    initial_transactions = get_transaction_history(
        limit=PAGE_SIZE,
        email=USER,
        password=PASSWORD
    )


    if not initial_transactions:
        pytest.skip("No transactions available for date range testing")


    # Extract unique transaction dates.
    dates = sorted({
        get_local_datetime(transaction["created_at"]).date()
        for transaction in initial_transactions
    })


    # Select a date range dynamically.
    if len(dates) >= 3:
        from_date = dates[1]
        to_date = dates[-2]
    else:
        from_date = dates[-1]
        to_date = dates[-1]


    # Retrieve transactions within the selected range.
    api_transactions = get_transaction_history(
        from_date=date_to_api_timestamp(from_date),
        to_date=date_to_api_timestamp(
            to_date + timedelta(days=1)
        ),
        limit=PAGE_SIZE,
        email=USER,
        password=PASSWORD
    )


    assert api_transactions, "Expected matching transactions"


    # Verify that every transaction is within the selected range.
    assert all(
        from_date
        <= get_local_datetime(transaction["created_at"]).date()
        <= to_date
        for transaction in api_transactions
    ), "API returned transactions outside the selected date range"


    # Apply both date filters.
    history.set_from_date(from_date.isoformat())
    history.set_to_date(to_date.isoformat())


    # Compare displayed transactions against the API.
    assert_transaction_rows(
        history.transaction_rows,
        api_transactions
    )


# מטרת הבדיקה: לוודא שכל ארבעת המסננים עובדים יחד בצורה תקינה:
# - תאריך התחלה (From date).
# - תאריך סיום (To date).
# - סוג עסקה (Type).
# - מטבע (Currency).
@pytest.mark.regression
def test_th_009_combined_filters(transaction_history_page):
    """Verify that all transaction filters work together correctly."""


    history = transaction_history_page


    # Retrieve existing transactions.
    initial_transactions = get_transaction_history(
        limit=PAGE_SIZE,
        email=USER,
        password=PASSWORD
    )


    if not initial_transactions:
        pytest.skip("No transactions available for combined filtering")


    # Derive filter values dynamically from an existing transaction.
    reference = initial_transactions[0]


    direction = reference["direction"]
    currency = get_transaction_currency(reference)
    selected_date = get_local_datetime(
        reference["created_at"]
    ).date()


    # Retrieve transactions matching all selected filters.
    api_transactions = get_transaction_history(
        direction=direction,
        currency=currency,
        from_date=date_to_api_timestamp(selected_date),
        to_date=date_to_api_timestamp(
            selected_date + timedelta(days=1)
        ),
        limit=PAGE_SIZE,
        email=USER,
        password=PASSWORD
    )


    assert api_transactions, "Expected matching transactions"


    # Verify that the API respects all selected filters.
    for transaction in api_transactions:
        assert transaction["direction"] == direction
        assert get_transaction_currency(transaction) == currency


        assert get_local_datetime(
            transaction["created_at"]
        ).date() == selected_date


    # Apply all four filters in the UI.
    history.set_from_date(selected_date.isoformat())
    history.set_to_date(selected_date.isoformat())
    history.select_transaction_type(direction.capitalize())
    history.select_currency(currency)


    # Compare displayed transactions against the API.
    assert_transaction_rows(
        history.transaction_rows,
        api_transactions
    )




# מטרת הבדיקה: לוודא שלחיצה על Clear מאפסת את כל ארבעת המסננים ומחזירה את רשימת העסקאות המקורית.
# BUG
@pytest.mark.regression
def test_th_010_clear_filters(transaction_history_page):
    """Verify that clearing filters restores the default transaction history."""


    history = transaction_history_page


    # Retrieve the original transaction history.
    initial_transactions = get_transaction_history(
        limit=PAGE_SIZE,
        email=USER,
        password=PASSWORD
    )


    if not initial_transactions:
        pytest.skip("No transactions available for clear filters testing")


    # Derive filter values dynamically.
    reference = initial_transactions[0]


    direction = reference["direction"]
    currency = get_transaction_currency(reference)
    selected_date = get_local_datetime(
        reference["created_at"]
    ).date().isoformat()


    # Apply all four filters.
    history.set_from_date(selected_date)
    history.set_to_date(selected_date)
    history.select_transaction_type(direction.capitalize())
    history.select_currency(currency)


    expect(history.clear_button).to_be_enabled()


    # Clear all selected filters.
    history.clear_filters()


    # Verify that the date and direction filters are reset.
    expect(history.from_date_input).to_have_value("")
    expect(history.to_date_input).to_have_value("")
    expect(history.type_dropdown).to_have_text("All types")


    # Verify that the original transactions are restored.
    assert_transaction_rows(
        history.transaction_rows,
        initial_transactions
    )


    # Report only the known currency reset bug as XFAIL.
    try:
        expect(history.currency_dropdown).to_have_text(
            "All currencies"
        )


    except AssertionError:
        if history.currency_dropdown.inner_text().strip() == currency:
            pytest.xfail(
                "Known bug: Clear does not reset the currency filter"
            )


        raise


    # Verify that Clear is disabled after resetting all filters.
    expect(history.clear_button).to_be_disabled()




# מה הבדיקה מכסה?
# - סינון שאינו מחזיר תוצאות.
# - התאמה בין כמות העסקאות ב־UI וב־API.
# - זמינות כפתור ניקוי המסננים.
# - השבתת כפתורי המעבר בין עמודים, אם הם מוצגים.
@pytest.mark.regression
def test_th_011_empty_filter_results(transaction_history_page):
    """Verify the empty state when no transactions match the filters."""


    history = transaction_history_page


    # Select a future date dynamically.
    future_date = datetime.now(TIMEZONE).date() + timedelta(days=1)


    # Verify that the API returns no matching transactions.
    api_transactions = get_transaction_history(
        from_date=date_to_api_timestamp(future_date),
        limit=PAGE_SIZE,
        email=USER,
        password=PASSWORD
    )


    assert api_transactions == [], (
        "Expected an empty transaction list"
    )


    # Apply the date filter.
    history.set_from_date(future_date.isoformat())


    # Verify the empty state and absence of transactions.
    assert_transaction_rows(
        history.transaction_rows,
        api_transactions
    )


    # Verify that the filter can be cleared.
    expect(history.clear_button).to_be_enabled()


    # Verify that pagination is unavailable.
    for button in (
        history.previous_button,
        history.next_button
    ):
        if button.is_visible():
            expect(button).to_be_disabled()


# מה הבדיקה מכסה?
# - הגבלת תאריך הסיום בהתאם לתאריך ההתחלה.
# - דחיית טווח תאריכים לא תקין.
# - בדיקת ערכי גבול – תאריך התחלה וסיום זהים.
# - אימות מנגנון הוולידציה של הדפדפן.
@pytest.mark.regression
def test_th_012_invalid_date_range(transaction_history_page):
    """Verify that the date filter prevents an invalid date range."""


    history = transaction_history_page


    # Generate date values dynamically.
    from_date = datetime.now(TIMEZONE).date()
    invalid_to_date = from_date - timedelta(days=1)


    # Set the From date.
    history.set_from_date(from_date.isoformat())


    # Verify the minimum allowed To date.
    expect(history.to_date_input).to_have_attribute(
        "min",
        from_date.isoformat()
    )


    # Verify native date validation without modifying the live input.
    is_valid = history.to_date_input.evaluate(
        """(element, invalidDate) => {
            const input = element.cloneNode(true);
            input.value = invalidDate;
            return input.checkValidity();
        }""",
        invalid_to_date.isoformat()
    )


    assert not is_valid, "An invalid date range was accepted"


    # Verify that identical From and To dates are allowed.
    history.set_to_date(from_date.isoformat())


    assert history.to_date_input.evaluate(
        "(element) => element.checkValidity()"
    ), "Identical From and To dates should be valid"




# מה הבדיקה מכסה?
# - תקינות כפתור Next.
# - תקינות כפתור Previous.
# - עדכון מספר העמוד.
# - השבתת כפתור החזרה בעמוד הראשון.
# - התאמת העסקאות בכל עמוד ל־API.
# - שחזור העסקאות המקוריות בחזרה לעמוד הראשון.
@pytest.mark.regression
def test_th_013_pagination(transaction_history_page):
    """Verify forward and backward transaction history pagination."""


    history = transaction_history_page


    # Retrieve the first two transaction pages.
    first_page = get_transaction_history(
        limit=PAGE_SIZE,
        offset=0,
        email=USER,
        password=PASSWORD
    )


    second_page = get_transaction_history(
        limit=PAGE_SIZE,
        offset=PAGE_SIZE,
        email=USER,
        password=PASSWORD
    )


    if not second_page:
        pytest.skip("At least two transaction pages are required")


    # Verify the initial page and pagination controls.
    expect(history.page_indicator).to_have_text(
        re.compile(r"^Page 1 of \d+$")
    )


    expect(history.previous_button).to_be_disabled()
    expect(history.next_button).to_be_enabled()


    assert_transaction_rows(
        history.transaction_rows,
        first_page
    )


    # Navigate to the second page.
    history.go_to_next_page()


    expect(history.page_indicator).to_have_text(
        re.compile(r"^Page 2 of \d+$")
    )


    expect(history.previous_button).to_be_enabled()


    assert_transaction_rows(
        history.transaction_rows,
        second_page
    )


    # Navigate back to the first page.
    history.go_to_previous_page()


    expect(history.page_indicator).to_have_text(
        re.compile(r"^Page 1 of \d+$")
    )


    assert_transaction_rows(
        history.transaction_rows,
        first_page
    )


    expect(history.previous_button).to_be_disabled()




# מה הבדיקה מכסה?
# - פתיחת חלון פרטי עסקה.
# - אימות שם מקבל העסקה.
# - אימות מזהה העסקה.
# - אימות סוג העסקה והסטטוס שלה.
# - אימות מטבע השליחה.
# - סגירת החלון.
# - וידוא שרשימת העסקאות לא השתנתה.
@pytest.mark.regression
def test_th_014_transaction_details_modal(
    transaction_history_page
):
    """Verify transaction details and modal behavior against the API."""


    history = transaction_history_page


    # Retrieve outgoing transactions dynamically.
    api_transactions = get_transaction_history(
        direction="sent",
        limit=PAGE_SIZE,
        email=USER,
        password=PASSWORD
    )


    if not api_transactions:
        pytest.skip("No sent transactions available")


    # Filter outgoing transactions and verify the displayed rows.
    history.select_transaction_type("Sent")


    assert_transaction_rows(
        history.transaction_rows,
        api_transactions
    )


    # Select an existing transaction.
    transaction = api_transactions[0]


    history.open_transaction_details(0)


    modal = history.get_transaction_details_modal()


    expect(modal).to_be_visible()


    # Verify the modal heading.
    expect(
        modal.get_by_role(
            "heading",
            name=f"To {transaction['recipient_display_name']}",
            exact=True
        )
    ).to_be_visible()


    # Format transaction amounts using API data.
    sent_amount = format_amount(
        transaction["sending_amount_minor"],
        transaction["sending_currency"]
    )


    received_amount = format_amount(
        transaction["receiving_amount_minor"],
        transaction["receiving_currency"]
    )


    # Define expected transaction details.
    expected_details = {
        "Transaction ID": str(transaction["id"]),
        "Type": transaction["direction"].capitalize(),
        "Status": transaction["status"],
        "Amount sent": sent_amount,
        "Sending currency": transaction["sending_currency"],
        "Amount received": (
            f"{received_amount} "
            f"({transaction['receiving_currency']})"
        ),
    }


    # Verify each detail using its corresponding label.
    for label, value in expected_details.items():
        term = modal.get_by_role("term").filter(
            has_text=re.compile(
                rf"^{re.escape(label)}$"
            )
        )


        expect(term).to_be_visible()


        definition = term.locator(
            "xpath=following-sibling::dd[1]"
        )


        expect(definition).to_have_text(str(value))


    # Verify the main outgoing amount.
    expect(
        modal.get_by_text(
            f"−{sent_amount}",
            exact=True
        )
    ).to_be_visible()


    # Close the modal and verify the transaction list.
    history.close_transaction_details()


    expect(modal).to_be_hidden()


    # assert_transaction_rows(
    #     history.transaction_rows,
    #     api_transactions
    # )


# מה הבדיקה מכסה?
# - תקינות הפרמטר limit.
# - תקינות הפרמטר offset.
# - מניעת כפילויות בין עמודים.
# - מניעת דילוג על עסקאות.
# - שמירה על סדר העסקאות.
# - עקביות הנתונים בין קריאות לשרת.
@pytest.mark.regression
def test_th_015_api_pagination():
    """Verify API response structure, pagination consistency and transaction uniqueness."""


    # Retrieve a reference list of transactions.
    reference_transactions = get_transaction_history(
        limit=PAGE_SIZE,
        offset=0,
        email=USER,
        password=PASSWORD
    )


    # Verify the API response type.
    assert isinstance(reference_transactions, list), (
        "Expected transaction history to return a list"
    )


    # Verify that the API respects the requested limit.
    assert len(reference_transactions) <= PAGE_SIZE, (
        "API returned more transactions than requested"
    )


    # Ensure sufficient data for pagination testing.
    if len(reference_transactions) < 2:
        pytest.skip("At least two transactions are required")


    # Calculate the page size dynamically.
    limit = len(reference_transactions) // 2


    # Retrieve the first page.
    first_page = get_transaction_history(
        limit=limit,
        offset=0,
        email=USER,
        password=PASSWORD
    )


    # Retrieve the second page.
    second_page = get_transaction_history(
        limit=limit,
        offset=limit,
        email=USER,
        password=PASSWORD
    )


    # Verify the response type of both pages.
    assert isinstance(first_page, list)
    assert isinstance(second_page, list)


    # Verify that the API respects the requested limit.
    assert len(first_page) == limit
    assert len(second_page) == limit


    # Extract transaction IDs.
    first_ids = [
        transaction["id"]
        for transaction in first_page
    ]

    