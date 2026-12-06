"""Opaque cursors for keyset pagination.

A cursor is the sort values of the last row on a page (for example
view_count, published_at, id). The next page asks for rows that sort after
those values. Unlike OFFSET, this stays correct when new videos arrive
between requests, and the database never has to skip over earlier pages.
"""

import base64
import json
from datetime import datetime

from app.services.errors import BadRequestError


def encode_cursor(values: list[int | datetime]) -> str:
    plain = [v.isoformat() if isinstance(v, datetime) else v for v in values]
    raw = json.dumps(plain, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode_cursor(cursor: str, types: list[type]) -> list[int | datetime]:
    """Decode a cursor and check it has exactly the expected value types.

    Cursors come back from the client, so anything unexpected is a 400, not a crash.
    """
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        plain = json.loads(base64.urlsafe_b64decode(padded.encode()))
        if not isinstance(plain, list) or len(plain) != len(types):
            raise ValueError("wrong shape")
        return [_parse(value, expected) for value, expected in zip(plain, types, strict=True)]
    except (ValueError, TypeError) as error:
        raise BadRequestError("Invalid cursor") from error


def _parse(value: object, expected: type) -> int | datetime:
    if expected is datetime:
        if not isinstance(value, str):
            raise ValueError("expected a timestamp")
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            raise ValueError("timestamp needs a timezone")
        return parsed
    # bool is a subclass of int in Python, so rule it out explicitly.
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError("expected an integer")
    # Keep values inside Postgres bigint so a huge number cannot cause a 500.
    if abs(value) >= 2**63:
        raise ValueError("integer out of range")
    return value
