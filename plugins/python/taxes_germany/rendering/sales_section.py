"""The part "Owed and paid: sales and income" of the tab "Tax Payments".

In each year a section for each securities account. It has a line for each sale, and for
each dividend and interest: these only count at a bank abroad, so ``sales_section.js``
hides the others. It also fills the places and connects the fields with the entries.
"""

from collections import defaultdict
from typing import Any, Dict, List, Tuple, Union

from parse import Portfolio
from render import Column, Formatter, Markup, element, heading, markup, section, table, text_input
from render import transaction_cells as cells

from calculating import Results
from calculating.income import Income
from calculating.lump_sum import rules
from calculating.sales import PastSale

from . import labels
from .figures import (
    account_id,
    events_id,
    figure,
    introduction,
    listed,
    owed_and_paid,
    scrolling,
    status,
    sums,
    to_check,
    with_currency,
    year_id,
)
from .payment_form import payment_fields
from .remarks import remark_field

Event = Union[PastSale, Income]


def sales_section(results: Results, formatter: Formatter) -> Markup:
    currency = results.currencies.base_currency
    events = _events_of(results)
    # the latest on top
    years = sorted({year for year, _ in events}, reverse=True)

    return markup(
        heading(labels.SALES_HEADING, 2),
        listed(
            "sales",
            labels.NO_SALES,
            introduction(labels.SALES_INTRODUCTION),
            *(
                _year(
                    year,
                    [
                        _account(year, portfolio, events[(year, portfolio.uuid)], currency, formatter)
                        for portfolio in results.accounts
                        if (year, portfolio.uuid) in events
                    ],
                    currency,
                )
                for year in years
            ),
        ),
    )


def _events_of(results: Results) -> Dict[Tuple[int, str], List[Event]]:
    """Since the flat tax, by year and securities account: the latest on top."""
    found: Dict[Tuple[int, str], List[Event]] = defaultdict(list)

    for event in sorted((*results.sales, *results.income), key=lambda event: event.transaction.date, reverse=True):
        portfolio = event.portfolio if isinstance(event, Income) else event.transaction.portfolio
        if event.transaction.date.year >= rules.FIRST_YEAR_OF_LOSSES:
            found[(event.transaction.date.year, portfolio.uuid)].append(event)
    return found


def _year(year: int, accounts: List[Markup], currency: str) -> Markup:
    """A section: its line has the sums of the year."""
    name = events_id(year_id(year))
    course = labels.SALES_OF_YEAR % {"year": year, "return": year + 1}

    return section(markup("%s " % course, sums(*owed_and_paid(name, currency)), to_check(name)), *accounts)


def _account(year: int, portfolio: Portfolio, events: List[Event], currency: str, formatter: Formatter) -> Markup:
    """A section too: its line has the sums of the securities account, its last line is for all that is in it."""
    name = account_id(year, portfolio.uuid)

    return section(
        markup(
            "%s " % portfolio.name, sums(*owed_and_paid(events_id(name), currency)), to_check(events_id(name))
        ),
        scrolling(
            table(
                [
                    Column(labels.DATE),
                    Column(labels.TRANSACTION),
                    Column(with_currency(labels.TAXABLE, currency), numeric=True),
                    Column(with_currency(labels.TAX_OWED, currency), numeric=True),
                    Column(with_currency(labels.TAX_PAID, currency), numeric=True),
                    Column(with_currency(labels.OPEN, currency), numeric=True),
                    Column(labels.STATUS),
                    Column(with_currency(labels.PAID_FROM, currency)),
                    Column(labels.REFERENCE),
                    Column(with_currency(labels.AMOUNT, currency)),
                    Column(""),
                    Column(labels.REMARK),
                ],
                [*(_event(event, formatter) for event in events), _tax_return(year, events_id(name))],
            )
        ),
    )


def _event(event: Event, formatter: Formatter) -> List[Any]:
    transaction = event.transaction
    security = transaction.security
    name = [cells.kind(transaction), *([security.name] if security else [])]
    owed = text_input(
        numeric=True,
        # the script writes the calculated one: it counts without an entry
        placeholder=labels.MISSING,
        data_part="owed",
        aria_label="%s: %s" % (labels.TAX_OWED, " ".join([formatter.date(transaction.date), *name])),
    )

    return [
        formatter.date(transaction.date),
        element("span", labels.SEPARATOR.join(name), class_="tax-words", data_tax_event=transaction.uuid),
        figure(transaction.uuid, "taxable"),
        owed,
        figure(transaction.uuid, "paid"),
        figure(transaction.uuid, "open"),
        status(transaction.uuid),
        _paid_from(),
        *payment_fields(),
        remark_field(transaction.uuid),
    ]


def _tax_return(year: int, name: str) -> List[Any]:
    """What was paid for the securities account as a whole. The script hides it for a bank in Germany."""
    return [
        "",
        element("span", labels.TAX_RETURN_FOR % year, class_="tax-words", data_tax_return=name),
        *(figure(name, key) for key in ("taxable", "tax", "paid", "open")),
        element("span", "", class_="pp-chip", data_part="status"),
        _paid_from(),
        *payment_fields(),
        remark_field(name),
    ]


def _paid_from() -> Markup:
    """The script writes a line for each cash account."""
    return element("div", data_part="paid-from")
