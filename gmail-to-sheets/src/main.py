"""Entry point for Gmail-to-Sheets automation."""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Dict, List

from config import SHEET_ID, SHEET_RANGE, STATE_FILE, SUBJECT_KEYWORDS
from email_parser import ParsedEmail, parse_message
from gmail_service import (
    build_gmail_service,
    extract_plain_text,
    get_message,
    list_unread_message_ids,
    mark_as_read,
)
from sheets_service import append_rows, build_sheets_service

LOGGER = logging.getLogger(__name__)


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def load_state(state_path: Path) -> Dict[str, List[str]]:
    """Load the persisted state.

    The state file stores processed message IDs so the script can skip
    previously handled emails on future runs. This prevents duplicate rows
    even if Gmail returns overlapping unread messages.
    """
    if not state_path.exists():
        return {"processed_ids": []}
    return json.loads(state_path.read_text())


def save_state(state_path: Path, state: Dict[str, List[str]]) -> None:
    state_path.write_text(json.dumps(state, indent=2))


def should_process_email(parsed: ParsedEmail) -> bool:
    if not SUBJECT_KEYWORDS:
        return True
    subject_lower = parsed.subject.lower()
    return any(keyword.lower() in subject_lower for keyword in SUBJECT_KEYWORDS)


def main() -> None:
    configure_logging()

    repo_root = Path(__file__).resolve().parents[1]
    credentials_path = repo_root / "credentials" / "credentials.json"
    token_path = repo_root / "credentials" / "token.json"

    if not credentials_path.exists():
        raise FileNotFoundError(
            "Missing credentials.json. Place your OAuth client file in "
            f"{credentials_path}."
        )

    state_path = repo_root / STATE_FILE
    state = load_state(state_path)
    processed_ids = set(state.get("processed_ids", []))

    gmail_service = build_gmail_service(credentials_path, token_path)
    sheets_service = build_sheets_service(credentials_path, token_path)

    unread_ids = list_unread_message_ids(gmail_service)
    LOGGER.info("Found %d unread messages.", len(unread_ids))

    rows: List[List[str]] = []
    new_processed_ids: List[str] = []

    for message_id in unread_ids:
        if message_id in processed_ids:
            LOGGER.debug("Skipping already processed message: %s", message_id)
            continue

        message = get_message(gmail_service, message_id)
        plain_text = extract_plain_text(message.get("payload", {}))
        parsed = parse_message(message, plain_text)

        if not parsed or not should_process_email(parsed):
            LOGGER.info("Skipping message %s due to filters.", message_id)
            mark_as_read(gmail_service, message_id)
            new_processed_ids.append(message_id)
            continue

        rows.append([parsed.sender, parsed.subject, parsed.received_at, parsed.body])
        new_processed_ids.append(message_id)

    append_rows(sheets_service, SHEET_ID, SHEET_RANGE, rows)

    for message_id in new_processed_ids:
        mark_as_read(gmail_service, message_id)

    if new_processed_ids:
        processed_ids.update(new_processed_ids)
        save_state(state_path, {"processed_ids": sorted(processed_ids)})
        LOGGER.info("State saved with %d processed IDs.", len(processed_ids))
    else:
        LOGGER.info("No new messages processed; state unchanged.")


if __name__ == "__main__":
    main()
