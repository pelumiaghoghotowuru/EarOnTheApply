
from datetime import datetime, timedelta


def validate_dates(start_date, end_date):
    """Validate dates and return Gmail date filters."""

    try:
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("Dates must use YYYY-MM-DD format.")

    if start > end:
        raise ValueError("Start date cannot be after end date.")

    day_after_end = end + timedelta(days=1)

    return (
        f"after:{start.strftime('%Y/%m/%d')} "
        f"before:{day_after_end.strftime('%Y/%m/%d')}"
    )


def build_search_query(start_date, end_date, keywords, mode="ANY"):
    """Build a Gmail query for recruitment-related emails."""

    date_query = validate_dates(start_date, end_date)

    cleaned_keywords = []

    for keyword in keywords:
        phrase = keyword.strip().strip('"').strip()

        if phrase and phrase not in cleaned_keywords:
            cleaned_keywords.append(phrase)

    if not cleaned_keywords:
        raise ValueError("Please provide at least one search phrase.")

    mode = mode.upper().strip()

    if mode not in ("ANY", "ALL", "EXACT"):
        raise ValueError("Mode must be ANY, ALL, or EXACT.")

    quoted_phrases = [
        f'"{phrase}"'
        for phrase in cleaned_keywords
    ]

    if mode in ("ANY", "EXACT"):
        keyword_query = "{" + " ".join(quoted_phrases) + "}"
    else:
        keyword_query = " ".join(quoted_phrases)

    return f"{date_query} {keyword_query}"

def build_direct_application_query(start_date, end_date):
    """
    Find sent emails with PDF attachments whose subject
    contains the Application - prefix.
    """

    date_query = validate_dates(start_date, end_date)

    return (
        f'{date_query} '
        'in:sent has:attachment filename:pdf '
        'subject:"Application -"'
    )


def search_emails(service, query):
    """Search Gmail and retrieve all matching message IDs."""

    messages = []
    page_token = None
    seen_ids = set()

    while True:

        response = service.users().messages().list(
            userId="me",
            q=query,
            maxResults=500,
            pageToken=page_token
        ).execute()

        for message in response.get("messages", []):

            message_id = message.get("id")

            if message_id and message_id not in seen_ids:
                messages.append(message)
                seen_ids.add(message_id)

        page_token = response.get("nextPageToken")

        if not page_token:
            break

    return messages
