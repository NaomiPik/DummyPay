import re
from datetime import date, timezone, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo
from playwright.sync_api import Locator, expect


TIMEZONE = ZoneInfo("Asia/Jerusalem")
PAGE_SIZE = 20


CURRENCY_SYMBOLS = {
    "ILS": "₪",
    "USD": "$",
    "EUR": "€",
    "GBP": "£",
}


HEBREW_MONTHS = {
    1: "ינו׳",
    2: "פבר׳",
    3: "מרץ",
    4: "אפר׳",
    5: "מאי",
    6: "יוני",
    7: "יולי",
    8: "אוג׳",
    9: "ספט׳",
    10: "אוק׳",
    11: "נוב׳",
    12: "דצמ׳",
}


    # המרת זמן השרת לזמן המקומי
def get_local_datetime(timestamp: str) -> datetime:
    """Convert an API timestamp to the browser timezone."""


    return datetime.fromisoformat(timestamp).astimezone(TIMEZONE)


    # התאמת התאריך לפורמט המוצג באתר


def format_transaction_date(timestamp: str) -> str:
    """Format an API timestamp according to the UI date format."""


    date = get_local_datetime(timestamp)


    return (
        f"{date.day} ב{HEBREW_MONTHS[date.month]} "
        f"{date.year}, {date.hour}:{date.minute:02d}"
    )


    # המרת סכום מיחידות קטנות לסכום מוצג


def format_amount(amount_minor: int, currency: str) -> str:
    """Convert minor units into a formatted currency amount."""


    amount = Decimal(str(amount_minor)) / Decimal("100")


    return f"{CURRENCY_SYMBOLS[currency]}{amount:,.2f}"
# זיהוי המטבע לפי כיוון העסקה
def get_transaction_currency(transaction: dict) -> str:
    """Return the currency displayed for the transaction."""


    if transaction["direction"] == "sent":
        return transaction["sending_currency"]


    if transaction["direction"] == "received":
        return transaction["receiving_currency"]


    raise AssertionError("Unsupported transaction direction")
# בניית שורת העסקה הצפויה מתוך נתוני API
def build_expected_row(transaction: dict) -> str:
    """Build the expected UI row using backend transaction data."""


    direction = transaction["direction"]
    currency = get_transaction_currency(transaction)


    # Identify the counterparty and amount by direction.
    if direction == "sent":
        counterparty = f"To {transaction['recipient_display_name']}"
        amount_minor = transaction["sending_amount_minor"]
        sign = "−"


    else:
        amount_minor = transaction["receiving_amount_minor"]
        sign = "+"


        if transaction["type"] == "initial_grant":
            counterparty = "Welcome credit"
        else:
            counterparty = f"From {transaction['sender_display_name']}"


    # Format the transaction date and amount.
    date = format_transaction_date(transaction["created_at"])
    amount = format_amount(amount_minor, currency)


    return (
        f"{counterparty}\n"
        f"{direction.capitalize()} · {date}\n"
        f"{sign}{amount}"
    )


def parse_ui_transaction_date(row: str) -> datetime:
    """Extract and parse the displayed transaction date."""


    # Extract the date from the transaction row.
    match = re.search(
        r"(?:Sent|Received) · "
        r"(\d{1,2}) ב(\S+) (\d{4}), "
        r"(\d{1,2}):(\d{2})",
        row
    )


    assert match is not None, f"Invalid transaction date: {row!r}"


    day, month, year, hour, minute = match.groups()


    # Convert the Hebrew month name into a month number.
    month_numbers = {
        name: number
        for number, name in HEBREW_MONTHS.items()
    }


    return datetime(
        year=int(year),
        month=month_numbers[month],
        day=int(day),
        hour=int(hour),
        minute=int(minute)
    )


def date_to_api_timestamp(selected_date: date) -> str:
    """Convert a local date at midnight into a UTC API timestamp."""


    local_datetime = datetime.combine(
        selected_date,
        datetime.min.time(),
        tzinfo=TIMEZONE
    )


    return local_datetime.astimezone(timezone.utc).isoformat()

def assert_transaction_rows(rows: Locator, transactions: list[dict]) -> None:
    """Verify that the UI rows match the backend transactions, in order."""

    expect(rows).to_have_count(len(transactions))

    for index, transaction in enumerate(transactions):
        expected = "".join(build_expected_row(transaction).split())
        pattern = re.compile(
            r"\s*".join(re.escape(ch) for ch in expected)
        )
        expect(rows.nth(index)).to_have_text(pattern)