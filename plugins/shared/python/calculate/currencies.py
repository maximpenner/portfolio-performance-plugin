"""What one currency is worth in another, with the exchange rates of the file."""

from bisect import bisect_right
from datetime import date
from decimal import Decimal
from typing import Dict, Iterable, List, Optional

from parse import ExchangeRates

_ONE = Decimal(1)


class Currencies:
    """
    :param base_currency: of the file
    :param exchange_rates: the currencies in use against the base currency
    """

    def __init__(self, base_currency: str, exchange_rates: Iterable[ExchangeRates]):
        self.base_currency = base_currency
        # currency -> its rates against the base currency, whichever of the two costs the other
        self._series: Dict[str, ExchangeRates] = {}
        # and the days of these rates, to find one quickly
        self._days: Dict[str, List[date]] = {}

        for series in exchange_rates:
            if series.rates and base_currency in (series.base, series.term):
                currency = series.term if series.base == base_currency else series.base
                if currency not in self._series:
                    self._series[currency] = series
                    self._days[currency] = [quote.date for quote in series.rates]

    def rate(self, source: Optional[str], target: Optional[str], on: Optional[date] = None) -> Optional[Decimal]:
        """What one unit of ``source`` is worth in ``target``. None without an exchange rate.

        :param on: with the rate of this day, or the last one before it; None: with the last rate known.
            A day before the first rate known gets that one
        """
        if source is None or target is None:
            return None
        if source == target:
            return _ONE

        source_in_base, target_in_base = self._in_base(source, on), self._in_base(target, on)
        if source_in_base is None or target_in_base is None:
            return None
        return source_in_base / target_in_base

    def to_base(self, value: Decimal, currency: Optional[str], on: Optional[date] = None) -> Optional[Decimal]:
        """An amount in the base currency. None without an exchange rate.

        :param on: as for ``rate``
        """
        rate = self.rate(currency, self.base_currency, on)
        return None if rate is None else value * rate

    def _in_base(self, currency: str, on: Optional[date]) -> Optional[Decimal]:
        if currency == self.base_currency:
            return _ONE
        if currency not in self._series:
            return None

        series = self._series[currency]
        place = len(series.rates) if on is None else bisect_right(self._days[currency], on)
        value = series.rates[max(0, place - 1)].value
        if value <= 0:
            return None
        # EUR/USD 1.07: one unit of the base costs 1.07 units of the term
        return _ONE / value if series.base == self.base_currency else value
