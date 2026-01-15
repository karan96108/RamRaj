"""Shared configuration for Gmail-to-Sheets automation."""
from pathlib import Path

# OAuth scopes required for Gmail read/modify and Sheets append access.
SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/spreadsheets",
]

# Google Sheet ID (the long ID in the sheet URL).
SHEET_ID = "YOUR_SHEET_ID_HERE"

# Sheet range (tab name + columns). For example: "Inbox!A:D".
SHEET_RANGE = "Inbox!A:D"

# State file to persist processed message IDs between runs.
STATE_FILE = Path("state.json")

# Optional subject-based filtering. Leave empty list to disable.
SUBJECT_KEYWORDS = []
