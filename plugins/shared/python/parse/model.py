"""The objects a plugin works with.

Only what plugins have needed so far is modelled. Everything else is still
available, untouched, in ``Document.raw``.
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Mapping, Optional, Tuple


@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: str


class UnitKind(Enum):
    FEE = "FEE"
    TAX = "TAX"
    GROSS_VALUE = "GROSS_VALUE"


@dataclass(frozen=True)
class Unit:
    """A part of a transaction's amount: its fee, its tax or its gross value."""

    kind: UnitKind
    amount: Money
    # set if the part was originally in another currency
    forex: Optional[Money] = None
    exchange_rate: Optional[Decimal] = None


@dataclass(frozen=True)
class Quote:
    """A value on a day: the price of a security or an exchange rate."""

    date: date
    value: Decimal


@dataclass(frozen=True)
class Security:
    uuid: str
    name: str
    currency: Optional[str]
    isin: Optional[str]
    wkn: Optional[str]
    ticker: Optional[str]
    retired: bool
    # historical prices of one share in ``currency``, oldest first
    prices: Tuple[Quote, ...] = field(default=(), repr=False)
    # the price Portfolio Performance fetched last, kept apart from the history; None if it has none with a date
    latest: Optional[Quote] = None

    @property
    def last_price(self) -> Optional[Quote]:
        """The newest price known: of the history or the one fetched last."""
        candidates = ([self.latest] if self.latest else []) + list(self.prices[-1:])
        return max(candidates, key=lambda quote: quote.date, default=None)


@dataclass(frozen=True)
class ExchangeRates:
    """One unit of ``base`` costs ``value`` units of ``term``: EUR/USD 1.07."""

    base: str
    term: str
    # oldest first
    rates: Tuple[Quote, ...] = field(default=(), repr=False)


@dataclass(frozen=True)
class Account:
    """A cash account."""

    uuid: str
    name: str
    currency: str
    retired: bool


@dataclass(frozen=True)
class Portfolio:
    """A securities account."""

    uuid: str
    name: str
    retired: bool
    reference_account: Optional[Account]


class TransactionKind(Enum):
    DEPOSIT = "DEPOSIT"
    REMOVAL = "REMOVAL"
    INTEREST = "INTEREST"
    INTEREST_CHARGE = "INTEREST_CHARGE"
    DIVIDEND = "DIVIDEND"
    FEE = "FEE"
    FEE_REFUND = "FEE_REFUND"
    TAX = "TAX"
    TAX_REFUND = "TAX_REFUND"
    PURCHASE = "PURCHASE"
    SALE = "SALE"
    CASH_TRANSFER = "CASH_TRANSFER"
    SECURITY_TRANSFER = "SECURITY_TRANSFER"
    INBOUND_DELIVERY = "INBOUND_DELIVERY"
    OUTBOUND_DELIVERY = "OUTBOUND_DELIVERY"


@dataclass(frozen=True)
class Transaction:
    """One event, even where Portfolio Performance books two records for it.

    A purchase or sale is booked in the securities account and in the cash
    account; here it is one transaction with both ``portfolio`` and
    ``account`` set. A transfer is booked on both sides; here it is one
    transaction seen from the sending side, with the receiving side in
    ``target_account`` or ``target_portfolio``.
    """

    uuid: str
    kind: TransactionKind
    date_time: datetime
    # the booked total; for a purchase it includes fees and taxes
    amount: Money
    shares: Optional[Decimal] = None
    security: Optional[Security] = None
    account: Optional[Account] = None
    portfolio: Optional[Portfolio] = None
    target_account: Optional[Account] = None
    target_portfolio: Optional[Portfolio] = None
    # what arrived, if it is another amount than the one that was sent, or in another currency
    target_amount: Optional[Money] = None
    units: Tuple[Unit, ...] = ()
    ex_date: Optional[date] = None
    note: Optional[str] = None
    source: Optional[str] = None
    # the parts that the input names but the file does not have, by the name of their field
    # here: "security", "account", "portfolio", "target_account", "target_portfolio".
    # Such a part is None above, like one the input does not name.
    dangling: Tuple[str, ...] = ()

    @property
    def date(self) -> date:
        return self.date_time.date()

    def units_of(self, kind: UnitKind) -> Tuple[Unit, ...]:
        return tuple(unit for unit in self.units if unit.kind is kind)


@dataclass(frozen=True)
class StatedPosition:
    """The shares of a security that Portfolio Performance itself counts in a securities account."""

    portfolio: Portfolio
    security: Security
    shares: Decimal


@dataclass(frozen=True)
class StatementOfAssets:
    """What Portfolio Performance has calculated for the day the plugin was run."""

    date: date
    # per securities account; an account or security without shares is not listed
    positions: Tuple[StatedPosition, ...]


@dataclass(frozen=True)
class ReportingPeriod:
    code: str
    label: str
    start: date
    end: date


@dataclass(frozen=True)
class Format:
    """How the language of Portfolio Performance writes numbers and dates."""

    # between the whole part and the decimals: "," in 1.234,56
    decimal_separator: str
    # between groups of three digits: "." in 1.234,56
    grouping_separator: str
    # day as "dd", month as "MM", year as "yyyy", for example "dd.MM.yyyy"
    date_pattern: str


@dataclass(frozen=True)
class Gui:
    """State of the user interface at the moment the plugin was run."""

    # language tag, for example "de-DE"
    locale: str
    format: Format
    # "light" or "dark"
    theme: str
    # color name to "#rrggbb", for output that cannot use the CSS variables
    colors: Mapping[str, str]
    today: date
    reporting_period: ReportingPeriod
    reporting_periods: Tuple[ReportingPeriod, ...]


@dataclass(frozen=True)
class FileInfo:
    label: str
    path: Optional[str]
    base_currency: str


@dataclass(frozen=True)
class Document:
    api_version: int
    generated_at: datetime
    gui: Gui
    file: FileInfo
    securities: Tuple[Security, ...]
    accounts: Tuple[Account, ...]
    portfolios: Tuple[Portfolio, ...]
    # oldest first
    transactions: Tuple[Transaction, ...]
    # the currencies in use against the base currency of the file
    exchange_rates: Tuple[ExchangeRates, ...]
    # sections Portfolio Performance could not build, as far as they are not read here: (section, message)
    errors: Tuple[Tuple[str, str], ...]
    # what the page of the plugin kept the last time (ppSaveState), as plain JSON data; None if nothing
    plugin_state: Any = None
    # None if the section was not asked for
    statement_of_assets: Optional[StatementOfAssets] = None
    # the complete document as it arrived
    raw: Mapping[str, Any] = field(repr=False, compare=False, default_factory=dict)
