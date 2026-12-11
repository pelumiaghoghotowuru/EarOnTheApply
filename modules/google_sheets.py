
import json
from pathlib import Path

from googleapiclient.errors import HttpError


# Project configuration
BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = BASE_DIR / "config"
SHEETS_CONFIG_FILE = CONFIG_DIR / "sheets_config.json"

SPREADSHEET_TITLE = "Ear On The Apply - Email Database"
SHEET_NAME = "Emails"

HEADERS = [
    "source_account",
    "message_id",
    "thread_id",
    "sender",
    "recipient",
    "cc",
    "subject",
    "date",
    "body",
    "labels",
    "email_direction",
    "application_type",
    "attachment_filenames"
]


def get_or_create_spreadsheet(service):
    """
    Retrieve the saved spreadsheet ID or create
    a new master spreadsheet using the personal account.
    """

    CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    if SHEETS_CONFIG_FILE.exists():

        with open(SHEETS_CONFIG_FILE, "r", encoding="utf-8") as file:
            config = json.load(file)

        spreadsheet_id = config.get("spreadsheet_id")

        if spreadsheet_id:
            return spreadsheet_id

    # Create a new spreadsheet
    spreadsheet = service.spreadsheets().create(
        body={
            "properties": {
                "title": SPREADSHEET_TITLE
            },
            "sheets": [
                {
                    "properties": {
                        "title": SHEET_NAME
                    }
                }
            ]
        },
        fields="spreadsheetId,spreadsheetUrl"
    ).execute()

    config = {
        "spreadsheet_id": spreadsheet["spreadsheetId"],
        "spreadsheet_url": spreadsheet["spreadsheetUrl"],
        "sheet_name": SHEET_NAME
    }

    with open(SHEETS_CONFIG_FILE, "w", encoding="utf-8") as file:
        json.dump(config, file, indent=4)

    print("\nGoogle spreadsheet created successfully.")
    print(f"Spreadsheet: {spreadsheet['spreadsheetUrl']}")

    return spreadsheet["spreadsheetId"]


def ensure_headers(service, spreadsheet_id):
    """Add missing headers without deleting existing data."""

    response = service.spreadsheets().values().get(
        spreadsheetId=spreadsheet_id,
        range=f"{SHEET_NAME}!1:1"
    ).execute()

    existing_headers = response.get("values", [])

    if not existing_headers:
        service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=f"{SHEET_NAME}!A1",
            valueInputOption="RAW",
            body={"values": [HEADERS]}
        ).execute()

        return

    current_headers = existing_headers[0]

    # Do not silently change the meaning or order of existing columns.
    if current_headers[:10] != HEADERS[:10]:
        raise ValueError(
            "Existing spreadsheet columns do not match "
            "the expected original database structure."
        )

    missing_headers = [
        header for header in HEADERS
        if header not in current_headers
    ]

    if missing_headers:
        service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=f"{SHEET_NAME}!A1",
            valueInputOption="RAW",
            body={"values": [current_headers + missing_headers]}
        ).execute()


def get_existing_message_ids(service, spreadsheet_id):
    """
    Retrieve existing source-account and message-ID pairs.
    """

    response = service.spreadsheets().values().get(
        spreadsheetId=spreadsheet_id,
        range=f"{SHEET_NAME}!A:B"
    ).execute()

    values = response.get("values", [])

    existing_ids = set()

    # Skip the header row
    for row in values[1:]:

        if len(row) >= 2:
            source_account = row[0]
            message_id = row[1]

            existing_ids.add((source_account, message_id))

    return existing_ids


def append_emails(service, emails, source_account):
    """
    Append only new emails to the master spreadsheet.

    Existing records are preserved.
    Duplicate messages are skipped.
    """

    spreadsheet_id = get_or_create_spreadsheet(service)

    ensure_headers(service, spreadsheet_id)

    existing_ids = get_existing_message_ids(
        service,
        spreadsheet_id
    )

    new_rows = []

    for email in emails:

        message_id = str(email.get("message_id", "")).strip()

        if not message_id:
            continue

        record_key = (source_account, message_id)

        # Skip previously stored emails
        if record_key in existing_ids:
            continue

        labels = email.get("labels", [])

        if isinstance(labels, list):
            labels = ", ".join(labels)

        body = str(email.get("body", ""))

        # Google Sheets cells have a maximum character limit.
        body = body[:49000]

        attachment_filenames = email.get("attachment_filenames", [])

        if isinstance(attachment_filenames, list):
            attachment_text = ", ".join(attachment_filenames)
        else:
            attachment_text = str(attachment_filenames)

        direction = email.get("email_direction", "")

        pdf_attachments = [
            filename for filename in attachment_filenames
            if filename.lower().endswith(".pdf")
        ]

        resume_names = [
            filename for filename in pdf_attachments
            if "resume" in filename.lower()
            or "résumé" in filename.lower()
            or "cv" in filename.lower()
        ]

        body_text = str(email.get("body", "")).lower()
        subject_text = str(email.get("subject", "")).lower()

        application_terms = [
            "application",
            "applying",
            "position",
            "job",
            "recruiter",
            "resume",
            "résumé",
            "curriculum vitae"
        ]

        if direction == "Outgoing" and pdf_attachments:
            if resume_names or any(
                term in body_text or term in subject_text
                for term in application_terms
            ):
                application_type = "Direct Email"
            else:
                application_type = "Review - Sent PDF"

        elif direction == "Incoming":
            application_type = "Recruitment Email"

        else:
            application_type = "Review"

        row = [
            source_account,
            message_id,
            email.get("thread_id", ""),
            email.get("sender", ""),
            email.get("recipient", ""),
            email.get("cc", ""),
            email.get("subject", ""),
            str(email.get("date", "")),
            body[:49000],
            labels,
            direction,
            application_type,
            attachment_text
        ]

        new_rows.append(row)

        # Prevent duplicates within the same execution
        existing_ids.add(record_key)

    if not new_rows:
        print(f"No new emails to add for account: {source_account}")
        return 0

    service.spreadsheets().values().append(
        spreadsheetId=spreadsheet_id,
        range=f"{SHEET_NAME}!A:M",
        valueInputOption="RAW",
        insertDataOption="INSERT_ROWS",
        body={
            "values": new_rows
        }
    ).execute()

    print(
        f"Added {len(new_rows)} new emails "
        f"from {source_account}."
    )

    return len(new_rows)


def get_spreadsheet_url():
    """
    Return the saved Google Sheets URL.
    """

    if not SHEETS_CONFIG_FILE.exists():
        return None

    with open(SHEETS_CONFIG_FILE, "r", encoding="utf-8") as file:
        config = json.load(file)

    return config.get("spreadsheet_url")
