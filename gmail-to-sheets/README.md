# Gmail to Google Sheets Automation

A production-ready Python 3 automation that reads **unread** Gmail messages from your Inbox and appends them to a Google Sheet using **OAuth 2.0** (no service accounts).

## Architecture (high-level)

```
┌────────────┐   OAuth 2.0   ┌────────────────┐   Append rows   ┌───────────────┐
│  main.py   ├──────────────►│ Gmail API       │───────────────►│ Google Sheets  │
│            │               │ (Unread Inbox)  │                │ API            │
│            │               └────────────────┘                └───────────────┘
│            │
│            │  State file (state.json)
│            └──────────────► Skips processed message IDs
└────────────┘
```

## Project Structure

```
gmail-to-sheets/
├── src/
│   ├── gmail_service.py
│   ├── sheets_service.py
│   ├── email_parser.py
│   └── main.py
├── credentials/
│   └── credentials.json
├── config.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Setup Instructions

1. **Clone and enter the project**
   ```bash
   cd gmail-to-sheets
   ```
2. **Create a virtual environment and install dependencies**
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. **Create OAuth credentials**
   - Go to the Google Cloud Console → APIs & Services → Credentials.
   - Create **OAuth Client ID** (Desktop app).
   - Download the JSON and save it to `credentials/credentials.json`.
4. **Enable required APIs**
   - Gmail API
   - Google Sheets API
5. **Configure the sheet**
   - Update `SHEET_ID` and `SHEET_RANGE` in `config.py`.
6. **Run**
   ```bash
   python src/main.py
   ```

## OAuth Flow

This project uses the OAuth 2.0 **Installed App** flow:
1. The first run launches a browser to authorize Gmail + Sheets access.
2. Tokens are saved to `credentials/token.json` for future runs.
3. Tokens refresh automatically when expired.

## Duplicate Prevention Logic

Duplicate rows are prevented by storing processed Gmail **message IDs** in `state.json`. Every run:
- Unread message IDs are fetched.
- IDs already in `state.json` are skipped.
- Only new IDs are appended to the sheet.

## State Persistence Method

`state.json` contains a list of processed message IDs. After appending rows and marking emails as read, IDs are persisted to avoid reprocessing. This allows the script to be safely rerun without duplicating data.

## Optional Features

- **Subject filtering**: configure `SUBJECT_KEYWORDS` in `config.py` to only process messages whose subject contains any of those keywords.
- **HTML → text conversion**: basic HTML stripping is applied if the body contains HTML tags.
- **Logging with timestamps**: default logging format includes timestamps.

## Challenge Faced + Solution

**Challenge**: Avoiding duplicate rows when Gmail returns overlapping unread messages across multiple runs.

**Solution**: Persist message IDs in `state.json` and skip any ID already processed. This guarantees idempotency even if Gmail returns older unread items.

## Known Limitations

- The HTML-to-text conversion is simple and may not preserve all formatting.
- Very large inboxes may require pagination logic if there are more than 100 unread messages (current max results is 100).
- The project appends raw text; no cell formatting is applied.
