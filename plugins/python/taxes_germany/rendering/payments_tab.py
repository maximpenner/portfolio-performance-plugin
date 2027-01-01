"""The tab "Taxable Events": what is owed and paid, and what every payment was for.

What is owed is in ``owed_section.py``. ``payments_tab.js`` fills the places of
the payments, and hides the years and the lines that say nothing.
"""

from itertools import groupby
from typing import Any, Iterable, List

from render import (
    Column,
    Formatter,
    Markup,
    button,
    copy_text,
    element,
    heading,
    markup,
    notice,
    paragraph,
    section,
    table,
)
from render import transaction_cells as cells

from calculating import Results
from calculating.payments import Payment

from . import labels
from .figures import figure, introduction, listed, scrolling, with_currency, words
from .owed_section import owed_section
from .remarks import remark_field


def payments_tab(results: Results, this_year: int, formatter: Formatter) -> Markup:
    if not results.booking.steps:
        return notice(labels.NO_TRANSACTIONS)

    currency = results.currencies.base_currency

    return markup(
        owed_section(results, this_year, formatter),
        _suggestions(currency),
        heading(labels.ALL_PAYMENTS_HEADING, 2),
        introduction(labels.ALL_PAYMENTS_INTRODUCTION),
        listed("payments", labels.NO_PAYMENTS, _payments(results, currency, formatter)),
    )


def _suggestions(currency: str) -> Markup:
    """Shown by the script if there are any; it writes a line for each."""
    return element(
        "div",
        heading(labels.SUGGESTIONS_HEADING, 2),
        paragraph(labels.SUGGESTIONS_INTRODUCTION, muted=True),
        scrolling(
            table(
                [
                    Column(labels.DATE),
                    Column(labels.SECURITY),
                    Column(with_currency(labels.AMOUNT, currency), numeric=True),
                    Column(labels.REFERENCE),
                    Column(labels.PAID_FOR),
                    Column(""),
                ],
                [],
            )
        ),
        element("p", button(labels.ACCEPT_ALL, data_tax_part="accept-all")),
        data_tax_part="suggestions",
        hidden=True,
    )


def _payments(results: Results, currency: str, formatter: Formatter) -> Markup:
    """A section for each year in which something was paid, the latest first, as in each of them."""
    years = groupby(results.payments[::-1], key=lambda payment: payment.transaction.date.year)
    return markup(*(_payments_in(year, payments, currency, formatter) for year, payments in years))


def _payments_in(year: int, payments: Iterable[Payment], currency: str, formatter: Formatter) -> Markup:
    """The script hides a deposit or a withdrawal unless it was added as a payment, and counts what is left."""
    return section(
        markup(year, element("span", "", class_="pp-muted", data_part="count")),
        scrolling(
            table(
                [
                    Column(labels.DATE),
                    Column(labels.TYPE),
                    Column(labels.BOOKED_FOR),
                    Column(labels.AMOUNT, numeric=True),
                    Column(labels.REFERENCE),
                    Column(labels.PAID_FOR),
                    Column(with_currency(labels.OTHER_TAXES, currency), numeric=True),
                    Column(""),
                    Column(labels.REMARK),
                ],
                [_payment(payment, formatter) for payment in payments],
            )
        ),
    )


def _payment(payment: Payment, formatter: Formatter) -> List[Any]:
    transaction = payment.transaction

    return [
        formatter.date(transaction.date),
        cells.kind(transaction),
        words(cells.subject(transaction)),
        cells.money(transaction.amount, formatter),
        copy_text(payment.reference),
        element("span", "", class_="tax-words", data_tax_payment=transaction.uuid),
        figure(transaction.uuid, "left"),
        button(labels.ASSIGN, data_tax_assign=transaction.uuid),
        remark_field(transaction.uuid, formatter.date(transaction.date), cells.kind(transaction)),
    ]
