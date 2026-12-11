
import time

from modules.authentication import (
    authenticate_gmail,
    authenticate_sheets
)

from modules.email_search import (
    build_search_query,
    build_direct_application_query,
    search_emails
)

from modules.email_reader import read_email

from modules.google_sheets import (
    append_emails,
    get_spreadsheet_url
)


RECRUITMENT_KEYWORDS = [
    "we have received your application",
    "application update",
    "indeed application",
    "your job application",
    "your application was sent",
    "we got your application",
    "job candidate profile",
    "thank you for your interest",
    "thanks for applying",
    "interview invitation",
    "assessment invitation",
    "unfortunately",
    "offer letter"
]


def get_search_inputs():

    print("\n========== EAR ON THE APPLY ==========")

    start_date = input(
        "\nStart date (YYYY-MM-DD): "
    ).strip()

    end_date = input(
        "End date (YYYY-MM-DD): "
    ).strip()

    print("\nSelect search category:")
    print("1. Recruitment Emails")
    print("2. Direct Applications (sent PDF attachments)")
    print("3. All Applications")

    category_choice = input("\nYour choice (1/2/3): ").strip()

    categories = {
        "1": "RECRUITMENT",
        "2": "DIRECT",
        "3": "ALL"
    }

    category = categories.get(category_choice)

    if not category:
        raise ValueError("Invalid search category.")

    mode = "ANY"

    if category in ("RECRUITMENT", "ALL"):

        print("\nRecruitment search phrases:")
        for phrase in RECRUITMENT_KEYWORDS:
            print(f" - {phrase}")

        print("\n1. Use the default phrases")
        print("2. Enter my own phrases")

        keyword_choice = input("\nYour choice (1/2): ").strip()

        if keyword_choice == "2":

            keyword_input = input(
                "\nEnter phrases separated by commas: "
            )

            keywords = [
                phrase.strip()
                for phrase in keyword_input.split(",")
                if phrase.strip()
            ]

        elif keyword_choice == "1":
            keywords = RECRUITMENT_KEYWORDS

        else:
            raise ValueError("Invalid phrase selection.")

        print("\nSearch mode:")
        print("1. ANY - Match at least one phrase")
        print("2. ALL - Match every phrase")
        print("3. EXACT - Match any complete quoted phrase")

        mode_choice = input("\nYour choice (1/2/3): ").strip()

        modes = {
            "1": "ANY",
            "2": "ALL",
            "3": "EXACT"
        }

        mode = modes.get(mode_choice)

        if not mode:
            raise ValueError("Invalid search mode.")

    else:
        keywords = []

    return start_date, end_date, category, keywords, mode


def process_account(account, start_date, end_date,
                    category, keywords, mode):

    print(f"\n========== {account.upper()} ACCOUNT ==========")

    gmail_service = authenticate_gmail(account)

    queries = []

    if category in ("RECRUITMENT", "ALL"):

        recruitment_query = build_search_query(
            start_date,
            end_date,
            keywords,
            mode
        )

        queries.append(("Recruitment Emails", recruitment_query))

    if category in ("DIRECT", "ALL"):

        direct_query = build_direct_application_query(
            start_date,
            end_date
        )

        queries.append(("Direct Applications", direct_query))

    email_list = []
    seen_ids = set()
    failed_count = 0

    for search_name, query in queries:

        print(f"\nSearching: {search_name}")
        print(f"Query: {query}")

        messages = search_emails(gmail_service, query)

        print(f"Matching emails found: {len(messages)}")

        for index, message in enumerate(messages, start=1):

            message_id = message["id"]

            if message_id in seen_ids:
                continue

            seen_ids.add(message_id)

            try:
                email_data = read_email(
                    gmail_service,
                    message_id
                )

                # Enforce subject prefix for direct applications
                if search_name == "Direct Applications":

                    subject = email_data.get("subject", "").strip()

                    if not subject.casefold().startswith("application -"):
                        print(f"Skipped unrelated email: {subject}")
                        continue

                email_list.append(email_data)

                print(
                    f"Retrieved {index}/{len(messages)}: "
                    f"{email_data.get('subject', 'No subject')}"
                )

            except Exception as error:
                failed_count += 1

                print(
                    f"Could not retrieve {message_id}: {error}"
                )

            time.sleep(1)

    print(f"\nSuccessfully retrieved: {len(email_list)}")
    print(f"Failed retrievals: {failed_count}")

    return email_list


def main():

    try:
        start_date, end_date, category, keywords, mode = (
            get_search_inputs()
        )

        print("\nConnecting to personal Google account...")
        sheets_service = authenticate_sheets()

        total_retrieved = 0
        total_added = 0

        for account in ["personal", "jobs"]:

            try:
                emails = process_account(
                    account,
                    start_date,
                    end_date,
                    category,
                    keywords,
                    mode
                )

                total_retrieved += len(emails)

                if emails:

                    added = append_emails(
                        sheets_service,
                        emails,
                        account
                    )

                    total_added += added

            except Exception as error:
                print(
                    f"\nError processing {account} account: {error}"
                )

        spreadsheet_url = get_spreadsheet_url()

        print("\n========== PROCESSING COMPLETE ==========")
        print(f"Emails retrieved: {total_retrieved}")
        print(f"New records added: {total_added}")
        print(
            f"Previously recorded or duplicate records skipped: "
            f"{total_retrieved - total_added}"
        )

        if spreadsheet_url:
            print("\nGoogle Sheets database:")
            print(spreadsheet_url)

    except KeyboardInterrupt:
        print("\nProcess interrupted.")

    except Exception as error:
        print(f"\nApplication error: {error}")


if __name__ == "__main__":
    main()
