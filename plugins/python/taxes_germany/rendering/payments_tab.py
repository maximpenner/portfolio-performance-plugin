"""The tab "Tax Payments": what was paid of the tax that is owed, and what every payment was for.

``payments_tab.js`` fills the places, connects the fields with the entries, and
hides the years and the lines that say nothing. The sales are in ``sales_section.py``.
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
from calculating.lump_sum import Year
from calculating.payments import Payment

from . import labels
from .figures import (
    abroad_id,
    account_id,
    course_of,
    figure,
    listed,
    paid_in,
    scrolling,
    sum_of,
    sums,
    with_currency,
    words,
    year_id,
)
from .payment_form import payment_fields
from .remarks import remark_field
from .sales_section import sales_section


def payments_tab(results: Results, formatter: Formatter) -> Markup:
    if not results.booking.steps:
        return notice(labels.NO_TRANSACTIONS)

    currency = results.currencies.base_currency

    return markup(
        _occasions(results, currency),
        sales_section(results, formatter),
        _suggestions(currency),
        heading(labels.ALL_PAYMENTS_HEADING, 2),
        paragraph(labels.ALL_PAYMENTS_INTRODUCTION, muted=True),
        listed("payments", labels.NO_PAYMENTS, _payments(results, currency, formatter)),
    )


def _occasions(results: Results, currency: str) -> Markup:
    """The tax of every year, also if none is due. The script shows the lines that belong to the banks."""
    return markup(
        heading(labels.OCCASIONS_HEADING, 2),
        listed(
            "occasions",
            labels.NO_OCCASIONS,
            paragraph(labels.OCCASIONS_INTRODUCTION, muted=True),
            # the latest on top
            *(_occasions_of(year, currency) for year in results.lump_sum.years[::-1]),
        ),
    )


def _occasions_of(year: Year, currency: str) -> Markup:
    """A section: its line has the sums of the year, below it is who pays the tax."""
    name = year_id(year.year)

    return section(
        markup(
            "%s " % course_of(year),
            sums(
                sum_of(labels.TAX_OWED, name, "tax", currency),
                sum_of(labels.TAX_PAID, name, "paid", currency),
                sum_of(labels.OPEN, name, "open", currency),
                *([markup(labels.NOT_OVER)] if year.is_preliminary else []),
            ),
        ),
        scrolling(
            table(
                [
                    Column(labels.TAX_OF),
                    Column(labels.PAID_IN),
                    Column(with_currency(labels.TAX_OWED, currency), numeric=True),
                    Column(with_currency(labels.TAX_PAID, currency), numeric=True),
                    Column(with_currency(labels.OPEN, currency), numeric=True),
                    Column(with_currency(labels.PAID_FROM, currency)),
                    Column(labels.REFERENCE),
                    Column(with_currency(labels.AMOUNT, currency)),
                    Column(""),
                    Column(labels.REMARK),
                ],
                _payers(year),
            )
        ),
    )


def _payers(year: Year) -> List[List[Any]]:
    """A line for each securities account: a bank in Germany takes the tax of its own. And one for the tax return."""

    def line(name: str, owner: str) -> List[Any]:
        return [
            element("span", owner, class_="tax-words", data_tax_occasion=name),
            paid_in(name),
            *(figure(name, key) for key in ("tax", "paid", "open")),
            # the script writes a line for each cash account
            element("div", data_part="paid-from"),
            # nothing was paid yet for the year that is not over
            *(("", "", "") if year.is_preliminary else payment_fields()),
            remark_field(name),
        ]

    return [
        *(line(account_id(year.year, held.portfolio.uuid), held.portfolio.name) for held in year.portfolios),
        line(abroad_id(year.year), labels.TAX_RETURN_FOR % year.received_on.year),
    ]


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
        remark_field(transaction.uuid),
    ]
