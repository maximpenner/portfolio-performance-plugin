"""Numbers and dates as text, written the way Portfolio Performance writes them."""

from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Optional

_ISO_DATE = "%Y-%m-%d"

# of a figure in a field: Portfolio Performance stores no more of a price
_MOST_DECIMALS = 8

# the tokens of ``Format.date_pattern`` and what Python calls them
_DATE_TOKENS = (("yyyy", "%Y"), ("MM", "%m"), ("dd", "%d"))


class Formatter:
    """
    :param format: the conventions of the user's language: ``Document.gui.format``, or
        any object with its fields ``decimal_separator``, ``grouping_separator`` and
        ``date_pattern``
    """

    def __init__(self, format: Any):  # noqa: A002 - the name of the field in the document
        self._decimal_mark = format.decimal_separator
        self._group_mark = format.grouping_separator
        self._date_pattern = _strftime_pattern(format.date_pattern)

    def number(self, value: Decimal, decimals: int = 2) -> str:
        rounded = value.quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)
        # format with the English marks, then swap them
        text = "{:,f}".format(rounded)
        return text.translate(str.maketrans({",": self._group_mark, ".": self._decimal_mark}))

    def plain(self, value: Decimal, fewest: int = 2) -> str:
        """As it stands in a field: with the decimals it has, at most eight, and no zeros behind them.

        :param fewest: decimals in any case
        """
        decimals = max(0, -value.normalize().as_tuple().exponent)
        return self.number(value, min(max(decimals, fewest), _MOST_DECIMALS))

    def amount(self, value: Decimal, currency: Optional[str] = None) -> str:
        text = self.number(value, 2)
        return "%s %s" % (text, currency) if currency else text

    def percent(self, fraction: Decimal, decimals: int = 2) -> str:
        """``0.0255`` becomes "2.55 %"."""
        return "%s %%" % self.number(fraction * 100, decimals)

    def shares(self, value: Decimal) -> str:
        """As many decimals as the value has, but no trailing zeros."""
        normalized = value.normalize()
        decimals = max(0, -normalized.as_tuple().exponent)
        return self.number(normalized, decimals)

    def date(self, value: date) -> str:
        return value.strftime(self._date_pattern)

    def date_time(self, value: datetime) -> str:
        """Without the time of day if it is midnight, which is how dates without time are stored."""
        if (value.hour, value.minute, value.second) == (0, 0, 0):
            return self.date(value.date())
        return "%s %s" % (self.date(value.date()), value.strftime("%H:%M"))


def _strftime_pattern(pattern: str) -> str:
    """"dd.MM.yyyy" becomes "%d.%m.%Y"; a pattern without all three parts becomes the ISO date."""
    if any(pattern.count(token) != 1 for token, _ in _DATE_TOKENS):
        return _ISO_DATE

    result = pattern.replace("%", "%%")
    for token, code in _DATE_TOKENS:
        result = result.replace(token, code)
    return result
