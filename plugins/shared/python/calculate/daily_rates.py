"""The exchange rates of a row of days."""

from datetime import date
from decimal import Decimal
from typing import Dict, List, Optional, Sequence

from .currencies import Currencies


class DailyRates:
    """What one unit of a currency is worth in the currency of the file, on each of the days."""

    def __init__(self, currencies: Currencies, days: Sequence[date]):
        self._currencies = currencies
        self._days = days
        # looked up once, however many securities have the currency
        self._found: Dict[Optional[str], Optional[List[Decimal]]] = {}

    def of(self, currency: Optional[str]) -> Optional[List[Decimal]]:
        """One rate per day; None if no exchange rate is known."""
        if currency not in self._found:
            base = self._currencies.base_currency
            rates = [self._currencies.rate(currency, base, day) for day in self._days]
            self._found[currency] = None if None in rates else rates

        return self._found[currency]
