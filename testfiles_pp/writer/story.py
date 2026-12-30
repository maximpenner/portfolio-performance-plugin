"""A test file told as a story: its securities, its accounts, what was booked and what must come out.

A story knows nothing of files. ``pp_xml`` writes it as a file of Portfolio
Performance, ``expectation`` writes what a plugin must find in it.
"""

from dataclasses import dataclass, field
from datetime import date, datetime, time
from decimal import ROUND_HALF_UP, Decimal
from enum import Enum
from typing import Dict, List, Optional, Sequence, Tuple, Union

Number = Union[str, int, Decimal]

CENT = Decimal("0.01")


def decimal(value: Number) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


def cents(value: Decimal) -> Decimal:
    """Money as it is booked: with two decimals."""
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def moment(day: str, at: Optional[str] = None) -> datetime:
    """
    :param day: "2021-03-15"
    :param at: the time of day, "15:30"; midnight if left out, as in a booking entered without a time
    """
    return datetime.combine(date.fromisoformat(day), time.fromisoformat(at) if at else time())


@dataclass(frozen=True)
class Security:
    name: str
    isin: str
    currency: str = "EUR"


@dataclass(frozen=True)
class Depot:
    """A securities account."""

    name: str


class Kind(Enum):
    # the values are the names of the kinds in the input of a plugin
    DEPOSIT = "DEPOSIT"
    DIVIDEND = "DIVIDEND"
    PURCHASE = "PURCHASE"
    SALE = "SALE"
    SECURITY_TRANSFER = "SECURITY_TRANSFER"
    INBOUND_DELIVERY = "INBOUND_DELIVERY"
    OUTBOUND_DELIVERY = "OUTBOUND_DELIVERY"


@dataclass(frozen=True)
class Forex:
    """The value of a booking in the currency of its security, and what one unit of that currency cost."""

    gross: Decimal
    currency: str
    rate: Decimal


@dataclass(frozen=True)
class Booking:
    kind: Kind
    when: datetime
    # the booked total: a purchase with its fee, a sale and a dividend without fee and tax
    amount: Decimal
    currency: str
    shares: Decimal = Decimal(0)
    security: Optional[Security] = None
    depot: Optional[Depot] = None
    # of a transfer: the receiving securities account
    target: Optional[Depot] = None
    fee: Decimal = Decimal(0)
    tax: Decimal = Decimal(0)
    # the value without fee and tax, in ``currency``
    gross: Decimal = Decimal(0)
    forex: Optional[Forex] = None


@dataclass(frozen=True)
class Tranche:
    """Shares that must be left of one purchase, with the price paid for one share."""

    acquired: date
    shares: Decimal
    price: Decimal


@dataclass(frozen=True)
class EnteredLosses:
    """What is entered for a year in the tab "Loss Pots" of the plugin ``taxes_germany``; None for an empty field."""

    # the securities account; None for the tax return with all banks abroad
    bank: Optional[str]
    year: int
    company_at_start: Optional[Decimal] = None
    other_at_start: Optional[Decimal] = None
    external: Optional[Decimal] = None


@dataclass(frozen=True)
class LossYear:
    """What this tab must show for a year. "company" is what it calls stock losses, "other" are all others."""

    # as in EnteredLosses
    bank: Optional[str]
    year: int
    company_at_start: Decimal
    other_at_start: Decimal
    company_gains: Decimal
    other_gains: Decimal
    external: Decimal
    tax: Decimal
    company_at_end: Decimal
    other_at_end: Decimal


@dataclass
class Story:
    file_name: str
    title: str
    # what the file is for, in a sentence or two
    purpose: str
    cash_account: str = "Cash Account"
    currency: str = "EUR"
    securities: List[Security] = field(default_factory=list)
    depots: List[Depot] = field(default_factory=list)
    bookings: List[Booking] = field(default_factory=list)
    # security name to (day, price), any order
    quotes: Dict[str, List[Tuple[date, Decimal]]] = field(default_factory=dict)
    # in the order in which they are sold, per securities account and security
    tranches: Dict[Tuple[str, str], Tuple[Tranche, ...]] = field(default_factory=dict)
    # the numbers of the transactions with securities, in booking order from 1, whose check must fail
    failing_steps: Tuple[int, ...] = ()
    # securities account and security whose shares must differ from those Portfolio Performance counts
    failing_comparisons: Tuple[Tuple[str, str], ...] = ()
    # What is entered in the plugin "taxes_germany": the securities that are shares of a company, the securities
    # accounts abroad, and the losses. With it the plugin must show "loss_years"; empty: nothing is said about them
    company_shares: List[str] = field(default_factory=list)
    abroad: List[str] = field(default_factory=list)
    entered_losses: List[EnteredLosses] = field(default_factory=list)
    loss_years: List[LossYear] = field(default_factory=list)

    # -------------------------------------------------------------- cast

    def security(self, name: str, isin: str, currency: str = "EUR") -> Security:
        security = Security(name, isin, currency)
        self.securities.append(security)
        self.quotes[name] = []
        return security

    def depot(self, name: str) -> Depot:
        depot = Depot(name)
        self.depots.append(depot)
        return depot

    # ---------------------------------------------------------- bookings

    def deposit(self, day: str, amount: Number) -> None:
        self.bookings.append(Booking(Kind.DEPOSIT, moment(day), cents(decimal(amount)), self.currency))

    def buy(
        self,
        day: str,
        depot: Depot,
        security: Security,
        shares: Number,
        price: Number,
        fee: Number = 0,
        at: Optional[str] = None,
        rate: Optional[Number] = None,
    ) -> None:
        """
        :param price: of one share, in the currency of the security
        :param rate: what one unit of the security's currency cost, if it is not the currency of the file
        """
        gross, forex = self._gross(security, decimal(shares), decimal(price), rate)
        self.bookings.append(
            Booking(
                Kind.PURCHASE,
                moment(day, at),
                gross + decimal(fee),
                self.currency,
                decimal(shares),
                security,
                depot,
                fee=decimal(fee),
                gross=gross,
                forex=forex,
            )
        )
        self.quote(security, day, price)

    def sell(
        self,
        day: str,
        depot: Depot,
        security: Security,
        shares: Number,
        price: Number,
        fee: Number = 0,
        tax: Number = 0,
        at: Optional[str] = None,
        rate: Optional[Number] = None,
    ) -> None:
        gross, forex = self._gross(security, decimal(shares), decimal(price), rate)
        self.bookings.append(
            Booking(
                Kind.SALE,
                moment(day, at),
                gross - decimal(fee) - decimal(tax),
                self.currency,
                decimal(shares),
                security,
                depot,
                fee=decimal(fee),
                tax=decimal(tax),
                gross=gross,
                forex=forex,
            )
        )
        self.quote(security, day, price)

    def transfer(
        self, day: str, source: Depot, target: Depot, security: Security, shares: Number, price: Number
    ) -> None:
        """
        :param price: of one share on that day; Portfolio Performance books a transfer with its value
        """
        value = cents(decimal(shares) * decimal(price))
        self.bookings.append(
            Booking(
                Kind.SECURITY_TRANSFER,
                moment(day),
                value,
                security.currency,
                decimal(shares),
                security,
                source,
                target,
                gross=value,
            )
        )
        self.quote(security, day, price)

    def deliver_in(self, day: str, depot: Depot, security: Security, shares: Number, price: Number) -> None:
        self._delivery(Kind.INBOUND_DELIVERY, day, depot, security, shares, price)

    def deliver_out(self, day: str, depot: Depot, security: Security, shares: Number, price: Number) -> None:
        self._delivery(Kind.OUTBOUND_DELIVERY, day, depot, security, shares, price)

    def dividend(self, day: str, security: Security, shares: Number, per_share: Number, tax: Number = 0) -> None:
        gross = cents(decimal(shares) * decimal(per_share))
        self.bookings.append(
            Booking(
                Kind.DIVIDEND,
                moment(day),
                gross - decimal(tax),
                self.currency,
                decimal(shares),
                security,
                tax=decimal(tax),
                gross=gross,
            )
        )

    def quote(self, security: Security, day: str, price: Number) -> None:
        """The price of one share on a day. A later price of the same day replaces the earlier one."""
        quotes = [quote for quote in self.quotes[security.name] if quote[0] != date.fromisoformat(day)]
        quotes.append((date.fromisoformat(day), decimal(price)))
        self.quotes[security.name] = quotes

    # ------------------------------------------------------ expectations

    def expect(self, depot: Depot, security: Security, tranches: Sequence[Tuple[str, Number, Number]]) -> None:
        """
        :param tranches: day of the purchase, shares left of it and price of one share, in the order
            in which they are sold
        """
        self.tranches[(depot.name, security.name)] = tuple(
            Tranche(date.fromisoformat(day), decimal(shares), decimal(price)) for day, shares, price in tranches
        )

    # ------------------------------------- losses, plugin "taxes_germany"

    def enter_company_share(self, *securities: Security) -> None:
        self.company_shares += [security.name for security in securities]

    def enter_abroad(self, *depots: Depot) -> None:
        self.abroad += [depot.name for depot in depots]

    def enter_losses(self, bank: Optional[Depot], year: int, **amounts: Number) -> None:
        """
        :param bank: None for the tax return with all banks abroad
        :param amounts: the fields of EnteredLosses that are not empty
        """
        known = {name: decimal(amount) for name, amount in amounts.items()}
        self.entered_losses.append(EnteredLosses(bank.name if bank else None, year, **known))

    def expect_losses(self, bank: Optional[Depot], *years: Sequence[Number]) -> None:
        """
        :param years: of each the year itself and then its figures, in the order of LossYear
        """
        name = bank.name if bank else None
        self.loss_years += [LossYear(name, year, *map(decimal, figures)) for year, *figures in years]

    # ------------------------------------------------------------ helpers

    def _gross(
        self, security: Security, shares: Decimal, price: Decimal, rate: Optional[Number]
    ) -> Tuple[Decimal, Optional[Forex]]:
        if security.currency == self.currency:
            if rate is not None:
                raise ValueError("a rate is only for a security in another currency: " + security.name)
            return cents(shares * price), None

        if rate is None:
            raise ValueError("a security in another currency needs a rate: " + security.name)

        foreign = cents(shares * price)
        return cents(foreign * decimal(rate)), Forex(foreign, security.currency, decimal(rate))

    def _delivery(self, kind: Kind, day: str, depot: Depot, security: Security, shares: Number, price: Number) -> None:
        value = cents(decimal(shares) * decimal(price))
        self.bookings.append(
            Booking(kind, moment(day), value, self.currency, decimal(shares), security, depot, gross=value)
        )
        self.quote(security, day, price)
