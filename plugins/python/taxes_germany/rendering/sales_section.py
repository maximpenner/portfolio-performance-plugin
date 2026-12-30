"""The part "Owed and paid: sales and income" of the tab "Tax Payments".

A line for each sale, and for each dividend and interest: these only count at a bank
abroad, so ``sales_section.js`` hides the others. It also fills the places and
connects the fields with the entries.
"""

from typing import Any, List, Union

from render import Column, Formatter, Markup, element, heading, markup, paragraph, section, table, text_input
from render import transaction_cells as cells

from calculating import Results
from calculating.income import Income
from calculating.lump_sum import rules
from calculating.sales import PastSale

from . import labels
from .figures import (
    events_id,
    figure,
    listed,
    return_id,
    scrolling,
    status,
    sum_of,
    sums,
    to_check,
    with_currency,
    with_tax_rate,
    words,
)
from .payment_form import payment_fields
from .remarks import remark_field

Event = Union[PastSale, Income]


def sales_section(results: Results, formatter: Formatter) -> Markup:
    currency = results.currencies.base_currency
    events = _events_of(results)
    years = sorted({event.transaction.date.year for event in events}, reverse=True)

    return markup(
        heading(labels.SALES_HEADING, 2),
        listed(
            "sales",
            labels.NO_SALES,
            paragraph(labels.SALES_INTRODUCTION, muted=True),
            with_tax_rate(labels.SALES_TAX_INTRODUCTION),
            *(
                _year(year, [event for event in events if event.transaction.date.year == year], currency, formatter)
                for year in years
            ),
        ),
    )


def _events_of(results: Results) -> List[Event]:
    """Since the flat tax: the latest on top, and within a day by securities account."""
    places = {portfolio.uuid: place for place, portfolio in enumerate(results.accounts)}
    events = [
        event
        for event in (*results.sales, *results.income)
        if event.transaction.date.year >= rules.FIRST_YEAR_OF_LOSSES
    ]
    events.sort(key=lambda event: places.get(_account_of(event).uuid, len(places)))
    return sorted(events, key=lambda event: event.transaction.date, reverse=True)


def _account_of(event: Event):
    return event.portfolio if isinstance(event, Income) else event.transaction.portfolio


def _year(year: int, events: List[Event], currency: str, formatter: Formatter) -> Markup:
    """A section: its line has the sums of the year, its last line is the tax return with all banks abroad."""
    name = events_id(year)

    return section(
        markup(
            "%s " % labels.SALES_OF_YEAR % {"year": year, "return": year + 1},
            sums(
                sum_of(labels.TAX_OWED, name, "tax", currency),
                sum_of(labels.TAX_PAID, name, "paid", currency),
                sum_of(labels.OPEN, name, "open", currency),
            ),
            to_check(name),
        ),
        scrolling(
            table(
                [
                    Column(labels.DATE),
                    Column(labels.TRANSACTION),
                    Column(labels.PORTFOLIO),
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
                [*(_event(event, formatter) for event in events), _tax_return(year)],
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
        words(_account_of(event).name),
        figure(transaction.uuid, "taxable"),
        owed,
        figure(transaction.uuid, "paid"),
        figure(transaction.uuid, "open"),
        status(transaction.uuid),
        _paid_from(),
        *payment_fields(),
        remark_field(transaction.uuid),
    ]


def _tax_return(year: int) -> List[Any]:
    name = return_id(year)

    return [
        "",
        element("span", labels.TAX_RETURN_FOR % year, class_="tax-words", data_tax_return=year),
        "",
        *(figure(name, key) for key in ("taxable", "tax", "paid", "open")),
        element("span", "", class_="pp-chip", data_part="status"),
        _paid_from(),
        *payment_fields(),
        remark_field(name),
    ]


def _paid_from() -> Markup:
    """The script writes a line for each cash account."""
    return element("div", data_part="paid-from")
