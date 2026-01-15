"""Parse Gmail message payloads into structured data."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from typing import Dict, Optional

LOGGER = logging.getLogger(__name__)


class _HTMLStripper(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._chunks: list[str] = []

    def handle_data(self, data: str) -> None:
        self._chunks.append(data)

    def get_text(self) -> str:
        return "".join(self._chunks)


def html_to_text(html: str) -> str:
    stripper = _HTMLStripper()
    stripper.feed(html)
    return stripper.get_text()


@dataclass
class ParsedEmail:
    sender: str
    subject: str
    received_at: str
    body: str


def _header_map(headers: list[Dict[str, str]]) -> Dict[str, str]:
    return {header["name"].lower(): header["value"] for header in headers}


def _parse_received_at(date_header: str) -> str:
    try:
        parsed = parsedate_to_datetime(date_header)
        if isinstance(parsed, datetime):
            return parsed.isoformat()
    except (TypeError, ValueError):
        LOGGER.warning("Unable to parse date header: %s", date_header)
    return date_header


def parse_message(message: dict, plain_text_body: str) -> Optional[ParsedEmail]:
    """Extract sender, subject, date, and body from a Gmail API message."""
    headers = message.get("payload", {}).get("headers", [])
    header_lookup = _header_map(headers)

    sender = header_lookup.get("from", "")
    subject = header_lookup.get("subject", "(no subject)")
    date_header = header_lookup.get("date", "")
    received_at = _parse_received_at(date_header) if date_header else ""

    body = plain_text_body or ""

    if "<" in body and ">" in body:
        body = html_to_text(body)

    return ParsedEmail(sender=sender, subject=subject, received_at=received_at, body=body)
