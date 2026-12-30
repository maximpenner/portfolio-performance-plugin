"""The figures of the law: sections 18 and 20 of the Investment Tax Act.

Everything that changes when the law or a yearly figure changes is in this
file. The base rate of a new year is published by the Federal Ministry of
Finance in January and must be added here. Until then it can be entered in the
page.
"""

from datetime import date, timedelta
from decimal import Decimal
from enum import Enum
from typing import Mapping, Optional, Tuple

# the Vorabpauschale exists since the reform of the Investment Tax Act
FIRST_YEAR = 2018

# by year, section 18 (4) of the Investment Tax Act
BASE_RATES: Mapping[int, Decimal] = {
    2018: Decimal("0.0087"),
    2019: Decimal("0.0052"),
    2020: Decimal("0.0007"),
    2021: Decimal("-0.0045"),
    2022: Decimal("-0.0005"),
    2023: Decimal("0.0255"),
    2024: Decimal("0.0229"),
    2025: Decimal("0.0253"),
    2026: Decimal("0.0320"),
}

# the part of the base rate that counts, section 18 (1) of the Investment Tax Act
BASE_INCOME_SHARE = Decimal("0.7")

# the flat tax of 25 % on income from capital plus the solidarity surcharge of 5.5 % of it; no church tax
TAX_RATE = Decimal("0.26375")

# The same with church tax, which lowers the flat tax: section 32d (1) of the Income Tax Act with 8 % in Bavaria
# and Baden-Württemberg, and with 9 % elsewhere
TAX_RATE_CHURCH_8 = Decimal("0.278186")
TAX_RATE_CHURCH_9 = Decimal("0.279951")

# since the flat tax a bank sets off losses and carries what is left into the next year
FIRST_YEAR_OF_LOSSES = 2009

MONTHS = 12
_SATURDAY = 5


class FundType(Enum):
    # in the order in which they are offered
    EQUITY = "equity"
    MIXED = "mixed"
    REAL_ESTATE = "real_estate"
    FOREIGN_REAL_ESTATE = "foreign_real_estate"
    OTHER = "other"
    # No funds, and so no Vorabpauschale. A loss on stocks lowers only the tax on gains on stocks,
    # section 20 (6) of the Income Tax Act; the last one is anything else, for example a bond
    COMPANY_SHARE = "company_share"
    NOT_A_FUND = "not_a_fund"


# the part of the income of a fund that is free of tax for private investors, section 20 of the Investment Tax Act
PARTIAL_EXEMPTIONS: Mapping[FundType, Decimal] = {
    FundType.EQUITY: Decimal("0.30"),
    FundType.MIXED: Decimal("0.15"),
    FundType.REAL_ESTATE: Decimal("0.60"),
    FundType.FOREIGN_REAL_ESTATE: Decimal("0.80"),
    FundType.OTHER: Decimal("0"),
}

# Portfolio Performance does not know what type a security is. Until another one is
# chosen in the page, every security counts as an equity fund.
DEFAULT_FUND_TYPE = FundType.EQUITY


def base_rate(year: int, entered: Mapping[int, Decimal]) -> Optional[Decimal]:
    """None if it is not known, or the year is before 2018.

    :param entered: the rates that are entered in the page. The one of a year that is in this file does not count
    """
    return BASE_RATES.get(year, entered.get(year))


def years_without_base_rate(this_year: int) -> Tuple[int, ...]:
    """Those whose rate is not in this file, up to this year: it can be entered."""
    return tuple(year for year in range(FIRST_YEAR, this_year + 1) if year not in BASE_RATES)


def months_counted(acquired: date, year: int) -> int:
    """One month less for each full month before the month of purchase, section 18 (2) of the Investment Tax Act."""
    if acquired.year < year:
        return MONTHS
    return MONTHS + 1 - acquired.month


def share_of_year(months: int) -> Decimal:
    """The part of a Vorabpauschale that is owed for shares counted for that many months."""
    return Decimal(months) / MONTHS


def received_on(year: int) -> date:
    """The day of the virtual gain, section 18 (3) of the Investment Tax Act: the first working day of the next year.

    A Saturday is not counted as one. The letters of the ministry do the
    same: for 2020 they name 4 January 2021, a Monday after a Saturday.
    """
    day = date(year + 1, 1, 2)
    while day.weekday() >= _SATURDAY:
        day += timedelta(days=1)
    return day


def return_paid_in(year: int) -> int:
    """The year in which the tax is paid if no bank takes it.

    It belongs into the tax return for the year of the virtual gain. That one is
    made, and its tax usually paid, in the year after it.
    """
    return received_on(year).year + 1
