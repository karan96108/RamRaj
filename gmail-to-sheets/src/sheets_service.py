"""Google Sheets API authentication and append helpers."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import List

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from config import SCOPES

LOGGER = logging.getLogger(__name__)


def _load_credentials(credentials_path: Path, token_path: Path) -> Credentials:
    creds = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            LOGGER.info("Refreshing OAuth token for Sheets.")
            creds.refresh(Request())
        else:
            LOGGER.info("Launching OAuth flow for Sheets access.")
            flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
            creds = flow.run_local_server(port=0)
        token_path.write_text(creds.to_json())
    return creds


def build_sheets_service(credentials_path: Path, token_path: Path):
    creds = _load_credentials(credentials_path, token_path)
    return build("sheets", "v4", credentials=creds)


def append_rows(service, sheet_id: str, sheet_range: str, rows: List[List[str]]) -> None:
    if not rows:
        LOGGER.info("No rows to append.")
        return

    body = {"values": rows}
    service.spreadsheets().values().append(
        spreadsheetId=sheet_id,
        range=sheet_range,
        valueInputOption="RAW",
        insertDataOption="INSERT_ROWS",
        body=body,
    ).execute()
    LOGGER.info("Appended %d rows to sheet.", len(rows))
