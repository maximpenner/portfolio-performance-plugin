"""Stage 2: how complete the prices of every security are.

Works on parsed objects only and returns plain result objects. No JSON, no
HTML and no formatting: a module here can be tested without a page.
"""

from dataclasses import dataclass
from datetime import date
from typing import Tuple

from parse import Document

from .coverage import LONG_GAP_DAYS, MOST_GAPS, Coverage, Gap, Missing, coverage_of
from .holdings import Holding, holdings_of

__all__ = ["LONG_GAP_DAYS", "MOST_GAPS", "Coverage", "Gap", "Missing", "Results", "calculate"]


@dataclass(frozen=True)
class Results:
    # the day the figures take for today
    today: date
    # every security of the file, by name
    securities: Tuple[Coverage, ...]

    @property
    def prices(self) -> int:
        """Of all securities together."""
        return sum(coverage.prices for coverage in self.securities)

    @property
    def with_missing_prices(self) -> int:
        """How many securities have prices missing."""
        return sum(1 for coverage in self.securities if coverage.missing)

    @property
    def years(self) -> Tuple[int, ...]:
        """Every year from the first one with a price, or with shares that miss it, to the last, the latest first."""
        years = {year for coverage in self.securities for year in coverage.prices_per_year}
        years.update(year for coverage in self.securities for year in coverage.years_without_prices)
        return tuple(range(max(years), min(years) - 1, -1)) if years else ()

    @property
    def longest_gaps(self) -> Tuple[Tuple[Coverage, Gap], ...]:
        """The listed gaps of all securities with their security, the longest first; of equal ones the latest."""
        gaps = [(coverage, gap) for coverage in self.securities for gap in coverage.longest_gaps]
        # stable: gaps that are the same in both stay in the order of the securities
        return tuple(sorted(gaps, key=lambda entry: (entry[1].days, entry[1].start), reverse=True))


def calculate(document: Document) -> Results:
    today = document.gui.today
    holdings = holdings_of(document.transactions, today)
    securities = sorted(document.securities, key=lambda security: (security.name.casefold(), security.uuid))

    return Results(
        today=today,
        securities=tuple(
            coverage_of(security, holdings.get(security.uuid, Holding()), today) for security in securities
        ),
    )
