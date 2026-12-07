"""
Small shared helpers.
"""

from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Iterable, Iterator, List


def chunked(items: Iterable, size: int) -> Iterator[List]:
    """
    Yield lists of at most `size` items.
    """

    if size < 1:
        raise ValueError("size must be at least 1")

    batch = []

    for item in items:

        batch.append(item)

        if len(batch) >= size:
            yield batch
            batch = []

    if batch:
        yield batch


def utc_now_iso() -> str:

    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def json_safe(value):
    """
    Convert database values to something JSON (and Salesforce) accepts.
    """

    if isinstance(value, Decimal):
        return float(value)

    if isinstance(value, datetime):

        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)

        return value.astimezone(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%S.000+0000"
        )

    if isinstance(value, date):
        return value.isoformat()

    if isinstance(value, (bytes, bytearray)):
        return bytes(value).decode("utf-8", errors="replace")

    return value
