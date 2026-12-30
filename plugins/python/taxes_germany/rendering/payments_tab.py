"""The tab "Tax Payments": what was paid of the tax that is owed, and what every payment was for.

``payments_tab.js`` fills the places and connects the fields with the entries.
"""

from typing import Any, List, Tuple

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
    table,
)
from render import transaction_cells as cells

from calculating import Results
from calculating.lump_sum import Year
from calculating.payments import Payment

from . import labels
from .figures import abroad_id, account_id, figure, listed, paid_in, scrolling, with_currency, words
from .payment_form import amount_field, message_place, reference_field
from .remarks import remark_field


def payments_tab(results: Results, formatter: Formatter) -> Markup:
    if not results.booking.steps:
        return notice(labels.NO_TRANSACTIONS)

    currency = results.currencies.base_currency

    return markup(
        _occasions(results, currency),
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
            scrolling(
                table(
                    [
                        Column(labels.BASE_RATE_OF),
                        Column(labels.PAID_IN),
                        Column(labels.TAX_OF),
                        Column(with_currency(labels.TAX_OWED, currency), numeric=True),
                        Column(with_currency(labels.TAX_PAID, currency), numeric=True),
                        Column(with_currency(labels.OPEN, currency), numeric=True),
                        Column(with_currency(labels.PAID_FROM, currency)),
                        Column(labels.REFERENCE),
                        Column(with_currency(labels.AMOUNT, currency)),
                        Column(""),
                        Column(labels.REMARK),
                    ],
                    # the latest on top
                    [line for year in results.lump_sum.years[::-1] for line in _occasions_of(year)],
                )
            ),
        ),
    )


def _occasions_of(year: Year) -> List[List[Any]]:
    """A line for each securities account: a bank in Germany takes the tax of its own. And one for the tax return."""
    hint = element("div", labels.NOT_OVER, class_="pp-muted") if year.is_preliminary else ""

    def line(name: str, owner: str) -> List[Any]:
        return [
            markup(element("strong", year.year, data_tax_occasion=name), hint),
            paid_in(name),
            words(owner),
            *(figure(name, key) for key in ("tax", "paid", "open")),
            # the script writes a line for each cash account
            element("div", data_part="paid-from"),
            # nothing was paid yet for the year that is not over
            *(("", "", "") if year.is_preliminary else _payment_fields()),
            remark_field(name),
        ]

    return [
        *(line(account_id(year.year, held.portfolio.uuid), held.portfolio.name) for held in year.portfolios),
        line(abroad_id(year.year), labels.TAX_RETURN_FOR % year.received_on.year),
    ]


def _payment_fields() -> Tuple[Markup, ...]:
    """What adds a payment to a line, see ``payment_form.py``."""
    return (
        reference_field(),
        amount_field(),
        element("div", button(labels.ADD, data_part="add"), message_place(), class_="tax-line"),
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
    """The latest first. The script hides a deposit or a withdrawal unless it was added as a payment."""
    return scrolling(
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
            [_payment(payment, formatter) for payment in results.payments[::-1]],
        )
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
