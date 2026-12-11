
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build


# Project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# OAuth configuration
CREDENTIALS_FILE = BASE_DIR / "config" / "credentials.json"
CONFIG_DIR = BASE_DIR / "config"

# Gmail permission
GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly"
]

# Personal account permissions
PERSONAL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/spreadsheets"
]


def get_credentials(account):
    """
    Authenticate a Google account and maintain
    a separate token for each account.
    """

    if account not in ("personal", "jobs"):
        raise ValueError("Account must be 'personal' or 'jobs'.")

    token_file = CONFIG_DIR / f"token_{account}.json"

    scopes = PERSONAL_SCOPES if account == "personal" else GMAIL_SCOPES

    creds = None

    if token_file.exists():
        creds = Credentials.from_authorized_user_file(
            str(token_file),
            scopes
        )

    # Check whether credentials are valid and contain required scopes
    if creds and not creds.has_scopes(scopes):
        creds = None

    if not creds or not creds.valid:

        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception:
                creds = None

        if not creds or not creds.valid:

            if not CREDENTIALS_FILE.exists():
                raise FileNotFoundError(
                    f"OAuth credentials not found: {CREDENTIALS_FILE}"
                )

            flow = InstalledAppFlow.from_client_secrets_file(
                str(CREDENTIALS_FILE),
                scopes
            )

            creds = flow.run_local_server(port=0)

    CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    with open(token_file, "w", encoding="utf-8") as token:
        token.write(creds.to_json())

    return creds


def authenticate_gmail(account):
    """Build Gmail API service for a selected account."""

    creds = get_credentials(account)

    return build(
        "gmail",
        "v1",
        credentials=creds
    )


def authenticate_sheets():
    """Build Google Sheets API service using personal account."""

    creds = get_credentials("personal")

    return build(
        "sheets",
        "v4",
        credentials=creds
    )
