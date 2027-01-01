"""Cells that several tables of the page have: a whole number, an average and a day."""

from datetime import date
from decimal import Decimal
from typing import Any, Optional

from render import Cell, Formatter


def count(value: Optional[int], formatter: Formatter) -> Any:
    """A whole number that sorts as a number, also where it is written with a separator. Empty without one."""
    if value is None:
        return ""
    return Cell(formatter.number(Decimal(value), 0), sort=value)


def average(value: Optional[Decimal], formatter: Formatter) -> Any:
    """A figure with one decimal that sorts as a number. Empty without one."""
    if value is None:
        return ""
    return Cell(formatter.number(value, 1), sort=value)


def day(value: Optional[date], formatter: Formatter) -> Any:
    """A day that sorts as a day, however it is written. Empty without one."""
    if value is None:
        return ""
    return Cell(formatter.date(value), sort=value)
