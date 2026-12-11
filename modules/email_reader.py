
import base64
import re

from bs4 import BeautifulSoup
from datetime import datetime, timezone
import time
import random
from googleapiclient.errors import HttpError


def decode_body(data):

    if not data:
        return ""

    # Gmail uses URL-safe Base64 encoding
    decoded = base64.urlsafe_b64decode(
        data + "=" * (-len(data) % 4)
    )

    return decoded.decode(
        "utf-8",
        errors="replace"
    )


def extract_email_body(payload):

    plain_text = []
    html_text = []

    def process_part(part):

        mime_type = part.get("mimeType", "")

        body_data = part.get(
            "body", {}
        ).get("data")

        if mime_type == "text/plain" and body_data:

            plain_text.append(
                decode_body(body_data)
            )

        elif mime_type == "text/html" and body_data:

            html_text.append(
                decode_body(body_data)
            )

        # Recursively inspect nested MIME parts
        for nested_part in part.get("parts", []):
            process_part(nested_part)

    process_part(payload)

    # Prefer plain-text content
    if plain_text:
        return "\n".join(plain_text).strip()

    # Fall back to HTML content
    if html_text:

        soup = BeautifulSoup(
            "\n".join(html_text),
            "html.parser"
        )

        return soup.get_text(
            separator="\n",
            strip=True
        )

    return ""

def get_email_with_retry(service, message_id, max_retries=5):
    for attempt in range(max_retries):
        try:
            return service.users().messages().get(
                userId="me",
                id=message_id,
                format="full"
            ).execute()

        except HttpError as error:
            error_message = str(error)

            is_rate_limit = (
                error.resp.status == 429
                or (
                    error.resp.status == 403
                    and (
                        "rateLimitExceeded" in error_message
                        or "userRateLimitExceeded" in error_message
                    )
                )
            )

            if not is_rate_limit or attempt == max_retries - 1:
                raise

            wait_time = (2 ** attempt) + random.uniform(0, 1)

            print(
                f"Gmail rate limit reached. "
                f"Retrying in {wait_time:.1f} seconds..."
            )

            time.sleep(wait_time)


def get_attachment_filenames(payload):
    """
    Collect attachment filenames without downloading attachments.
    """

    filenames = []

    def inspect_parts(part):
        filename = part.get("filename", "")

        if filename:
            filenames.append(filename)

        for child in part.get("parts", []):
            inspect_parts(child)

    inspect_parts(payload)

    return filenames


def read_email(service, message_id):

    message = get_email_with_retry(service, message_id)

    attachment_filenames = get_attachment_filenames(
    message.get("payload", {})
    )

    labels = message.get("labelIds", [])

    email_direction = (
        "Outgoing" if "SENT" in labels else "Incoming"
    )

    payload = message.get("payload", {})

    headers = payload.get("headers", [])

    # Extract headers
    header_data = {}

    for header in headers:

        name = header["name"].lower()

        if name in ["from", "to", "cc", "subject", "date"]:
            header_data[name] = header["value"]

    # Gmail internal date is a reliable timestamp
    internal_timestamp = int(
        message.get("internalDate", 0)
    )

    email_datetime = datetime.fromtimestamp(
        internal_timestamp / 1000,
        tz=timezone.utc
    )

    email_data = {

        "message_id": message.get("id"),

        "thread_id": message.get("threadId"),

        "sender": header_data.get("from", ""),

        "recipient": header_data.get("to", ""),

        "cc": header_data.get("cc", ""),

        "subject": header_data.get("subject", ""),

        "date": email_datetime.isoformat(),

        "body": extract_email_body(payload),

        "email_direction": email_direction,

        "attachment_filenames": attachment_filenames,

        "application_type": "",

        "labels": ", ".join(
            message.get("labelIds", [])
        )

    }

    return email_data
