EarOnTheApply

A play of words on the phrase,"Keep Your Ear On The Ground", the python application is a way for me to keep track of job applications
and measure the potential success rate between different provinces I have applied to, the different job titles, and job search engines. 

Features

Multiple Gmail Accounts: Retrieve emails from two Gmail accounts in one execution.
Recruitment Email Search: Identify recruitment communications using configurable keywords and search modes.
Direct Application Tracking: Identify sent job application emails using subject-line patterns and PDF attachment criteria.
Date Filtering: Search emails within a specified date range.
Email Extraction: Retrieve sender, recipient, subject, date, message body, labels, and attachment filenames.
Google Sheets Integration: Store extracted email records in a centralized spreadsheet.
Duplicate Prevention: Prevent previously collected emails from being added again.
Rate-Limit Handling: Implement retry logic and delays to help manage Gmail API usage.

Technologies
Python: Codebase is written entirely in Python
Gmail API, Google Sheets API, and Google OAuth 2.0: Google Cloud APIs and OAuth Client ID that were enabled for data retrival and storage
Google API Python Client and BeautifulSoup: Python dependencies and libraries needed to access the Google APIs
PostGreSQL: Storing Information in a database which would later be used in Power BI
Power BI: For data visualization

Project Structure
EarOnTheApply/
│
├── config/
│   ├── credentials.json       # Local OAuth credentials (not committed)
│   ├── token_personal.json    # Local personal Gmail token (not committed)
│   ├── token_jobs.json        # Local job-search Gmail token (not committed)
│   └── sheets_config.json     # Local spreadsheet configuration (not committed)
│
├── modules/
│   ├── __init__.py
│   ├── authentication.py
│   ├── email_search.py
│   ├── email_reader.py
│   └── google_sheets.py
│
├── main.py
├── requirements.txt
├── .gitignore
└── README.md

Setup
1. Clone the repository

git clone YOUR_REPOSITORY_URL
cd EarOnTheApply

2. Install dependencies

Create and activate a virtual environment:
python -m venv .venv

Install the required packages:
pip install -r requirements.txt

3. Configure Google Cloud

Create or configure a Google Cloud project and enable:

Gmail API
Google Sheets API

Configure an OAuth 2.0 Desktop application and download its credentials file.
Place the downloaded file inside the config directory and name it:
credentials.json
Add both Gmail accounts as OAuth test users if the application is still in testing mode.

4. Configure account access

The application uses two Gmail accounts:
Personal account: Authenticates Gmail access and owns the Google Sheets database.
Job-search account: Authenticates Gmail access for retrieving job-related emails.
On the first run, authorize each account through Google's OAuth consent process.
The application generates separate token files locally.

5. Run the application
python main.py
Follow the prompts to select the date range, email category, and keyword search preferences.

Data Storage

Retrieved email records are stored in a centralized Google Sheets spreadsheet.
The application uses the source account and Gmail message ID to identify unique records and avoid duplicate entries.
Existing records are preserved while newly discovered emails are appended.

Security
OAuth credentials, access tokens, and spreadsheet configuration files are excluded from version control through .gitignore.
The application uses read-only Gmail access and does not download email attachments. Attachment filenames are collected as metadata.