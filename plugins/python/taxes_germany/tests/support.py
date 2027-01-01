"""Shared by the tests: the import paths, the sample document and short ways to make objects."""

import sys
from contextlib import contextmanager
from dataclasses import replace
from datetime import date, datetime
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any, Iterable, Iterator, List, Optional, Sequence
from unittest import mock

# plugins/python/<plugin>/tests/support.py
PLUGIN = Path(__file__).resolve().parents[1]
SHARED = Path(__file__).resolve().parents[3] / "shared"

# the plugin's own stages, the library shared by all plugins, and what their tests share
for folder in (PLUGIN, SHARED / "python", SHARED / "testing"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from page_scripts import run_scripts  # noqa: E402
from parse import (  # noqa: E402
    Account,
    Document,
    Money,
    Portfolio,
    Quote,
    Security,
    Transaction,
    TransactionKind,
    Unit,
    UnitKind,
    read_document,
)

from calculating.lump_sum import rules  # noqa: E402
from parsing import file_key  # noqa: E402
from rendering.page import CALCULATION  # noqa: E402

BUY = TransactionKind.PURCHASE
SELL = TransactionKind.SALE
TRANSFER = TransactionKind.SECURITY_TRANSFER
DELIVERY_IN = TransactionKind.INBOUND_DELIVERY
DELIVERY_OUT = TransactionKind.OUTBOUND_DELIVERY


def run(*calls: Sequence[Any]) -> List[Any]:
    """What each call returns: the object in ``window``, its function and the arguments. Needs ``needs_engine``."""
    return run_scripts([PLUGIN / name for name in (*CALCULATION, "tests/calls.js")], calls)


def tax_on(amount: Decimal) -> Decimal:
    """What a bank takes: the flat tax in whole cents, and the surcharge on it without the rest of a cent."""
    cent = Decimal("0.01")
    flat = (amount.quantize(cent, ROUND_HALF_UP) * rules.FLAT_TAX).quantize(cent, ROUND_HALF_UP)
    return flat + (flat * rules.SOLIDARITY_SURCHARGE).quantize(cent, ROUND_DOWN)


def load_document() -> Document:
    """A purchase of 10 shares in 2023, their sale and a delivery of 1.5 shares in 2024, in one securities account."""
    with open(SHARED.parents[1] / "docs" / "api" / "input.example.json", encoding="utf-8") as stream:
        return read_document(stream)


def document(transactions: Iterable[Transaction], today: str, **others: Any) -> Document:
    """A file with these transactions, and with the securities and the accounts of both kinds that are in them."""
    sample = load_document()
    bookings = tuple(transactions)
    securities = {t.security.uuid: t.security for t in bookings if t.security}
    portfolios = {p.uuid: p for t in bookings for p in (t.portfolio, t.target_portfolio) if p}
    accounts = {t.account.uuid: t.account for t in bookings if t.account}

    fields = dict(
        gui=replace(sample.gui, today=day(today)),
        transactions=bookings,
        securities=tuple(securities.values()),
        portfolios=tuple(portfolios.values()),
        accounts=tuple(accounts.values()),
        exchange_rates=(),
        statement_of_assets=None,
    )
    return replace(sample, **{**fields, **others})


def with_entries(file: Document, **entered: Any) -> Document:
    """The file with what was entered for it in the page: see parsing/entries.js."""
    return replace(file, plugin_state={"files": {file_key(file.file): entered}})


@contextmanager
def without_base_rates(*years: int) -> Iterator[None]:
    """As if the base rates of these years were not in rules.py yet."""
    with mock.patch.dict(rules.BASE_RATES):
        for year in years:
            del rules.BASE_RATES[year]
        yield


def day(text: str) -> date:
    return date.fromisoformat(text)


def security(
    uuid: str = "S",
    name: str = "Example ETF",
    currency: str = "EUR",
    prices: Iterable[Quote] = (),
    latest: Optional[Quote] = None,
) -> Security:
    """:param latest: the price fetched last, which is not in the history"""
    return Security(
        uuid=uuid,
        name=name,
        currency=currency,
        isin=None,
        wkn=None,
        ticker=None,
        retired=False,
        prices=tuple(prices),
        latest=latest,
    )


def account(uuid: str = "A") -> Account:
    return Account(uuid=uuid, name="Cash " + uuid, currency="EUR", retired=False)


def portfolio(uuid: str = "P", uses: Optional[Account] = None) -> Portfolio:
    """:param uses: the cash account it is used with"""
    return Portfolio(uuid=uuid, name="Depot " + uuid, retired=False, reference_account=uses)


def booking(
    kind: TransactionKind,
    when: str,
    shares: Optional[str] = None,
    of: Optional[Security] = None,
    at: Optional[Portfolio] = None,
    to: Optional[Portfolio] = None,
    amount: str = "0",
    fee: Optional[str] = None,
    tax: Optional[str] = None,
    currency: str = "EUR",
    **others: Any,
) -> Transaction:
    """A transaction. Its uuid is made of its content, unless one is given.

    :param when: a day, or a day with a time of day: "2024-03-01T09:30:00"
    :param amount: the booked total: of a purchase with the fee and the tax, of a sale without them
    """
    parts = ((UnitKind.FEE, fee), (UnitKind.TAX, tax))

    fields = dict(
        uuid="%s %s %s" % (kind.value, when, shares),
        kind=kind,
        date_time=datetime.fromisoformat(when),
        amount=Money(Decimal(amount), currency),
        shares=None if shares is None else Decimal(shares),
        security=of,
        portfolio=at,
        target_portfolio=to,
        units=tuple(Unit(kind_of_part, Money(Decimal(part), currency)) for kind_of_part, part in parts if part),
    )
    return Transaction(**{**fields, **others})
