"""Conversion of single JSON values."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional


def to_decimal(value: Any) -> Optional[Decimal]:
    """Numbers arrive as ``int`` or, read with ``parse_float=Decimal``, as ``Decimal``."""
    if value is None:
        return None
    if isinstance(value, Decimal):
        return value
    # via str: a float must not bring its binary rounding along
    return Decimal(str(value))


def to_date(value: Optional[str]) -> Optional[date]:
    return date.fromisoformat(value) if value else None


def to_datetime(value: Optional[str]) -> Optional[datetime]:
    return datetime.fromisoformat(value) if value else None
