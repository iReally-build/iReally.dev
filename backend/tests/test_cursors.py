import base64
from datetime import UTC, datetime

import pytest

from app.services.cursors import decode_cursor, encode_cursor
from app.services.errors import BadRequestError


def test_cursor_round_trip():
    values = [42, datetime(2026, 1, 2, 3, 4, 5, 678901, tzinfo=UTC), 7]
    assert decode_cursor(encode_cursor(values), [int, datetime, int]) == values


def b64(text: str) -> str:
    return base64.urlsafe_b64encode(text.encode()).decode()


@pytest.mark.parametrize(
    "cursor",
    [
        "!!!",
        "abc",
        b64("not json"),
        b64('{"a":1}'),
        b64("[1]"),  # too few values
        b64('[1,"2026-01-01T00:00:00+00:00",2,3]'),  # too many
        b64('["x","2026-01-01T00:00:00+00:00",2]'),  # wrong type
        b64('[true,"2026-01-01T00:00:00+00:00",2]'),
        b64('[1,"yesterday",2]'),
        b64('[1,"2026-01-01T00:00:00",2]'),  # no timezone
        b64('[1,"2026-01-01T00:00:00+00:00",99999999999999999999999]'),
    ],
)
def test_bad_cursors_are_rejected(cursor):
    with pytest.raises(BadRequestError):
        decode_cursor(cursor, [int, datetime, int])
