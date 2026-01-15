"""Gmail API authentication and message retrieval."""
from __future__ import annotations

import base64
import logging
from email.message import Message
from pathlib import Path
from typing import Iterable, List

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from config import SCOPES

LOGGER = logging.getLogger(__name__)


def _load_credentials(credentials_path: Path, token_path: Path) -> Credentials:
    """Load OAuth credentials, refreshing or creating tokens as needed."""
    creds = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            LOGGER.info("Refreshing OAuth token.")
            creds.refresh(Request())
        else:
            LOGGER.info("Launching OAuth flow for Gmail access.")
            flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
            creds = flow.run_local_server(port=0)
        token_path.write_text(creds.to_json())
    return creds


def build_gmail_service(credentials_path: Path, token_path: Path):
    """Build an authenticated Gmail service client."""
    creds = _load_credentials(credentials_path, token_path)
    return build("gmail", "v1", credentials=creds)


def list_unread_message_ids(service, max_results: int = 100) -> List[str]:
    """List unread message IDs from the Inbox."""
    query = "is:unread in:inbox"
    response = (
        service.users()
        .messages()
        .list(userId="me", q=query, maxResults=max_results)
        .execute()
    )
    messages = response.get("messages", [])
    return [msg["id"] for msg in messages]


def get_message(service, message_id: str) -> dict:
    """Fetch a full Gmail message by ID."""
    return (
        service.users()
        .messages()
        .get(userId="me", id=message_id, format="full")
        .execute()
    )


def mark_as_read(service, message_id: str) -> None:
    """Remove the UNREAD label from a message."""
    service.users().messages().modify(
        userId="me", id=message_id, body={"removeLabelIds": ["UNREAD"]}
    ).execute()


def extract_plain_text(payload: dict) -> str:
    """Extract plain-text content from a Gmail message payload."""
    def decode_body(data: str) -> str:
        decoded_bytes = base64.urlsafe_b64decode(data.encode("utf-8"))
        return decoded_bytes.decode("utf-8", errors="replace")

    if "parts" not in payload:
        body = payload.get("body", {}).get("data")
        return decode_body(body) if body else ""

    for part in payload.get("parts", []):
        mime_type = part.get("mimeType", "")
        if mime_type == "text/plain" and part.get("body", {}).get("data"):
            return decode_body(part["body"]["data"])

    for part in payload.get("parts", []):
        if part.get("mimeType", "") == "text/html" and part.get("body", {}).get("data"):
            return decode_body(part["body"]["data"])

    return ""
