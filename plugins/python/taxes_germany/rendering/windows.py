"""The windows above the page: one for a tranche, a payment, and the loss pots of a year.

Each is made once, with its empty tables. ``windows.js`` and ``payment_window.js``
fill it when a button of the page asks for it.
"""

from typing import List, Sequence, Tuple

from render import Column, Markup, button, dialog, element, heading, key_values, markup, paragraph, table

from . import labels
from .figures import scrolling, with_currency
from .payment_form import amount_field, choice_list, message_place


def windows(currency: str) -> Markup:
    return element(
        "div",
        _window("tranche", labels.TRANCHE_WINDOW, _tranche(currency)),
        _window("payment", labels.PAYMENT_WINDOW, _payment(currency)),
        _window("pots", labels.POTS_WINDOW, _pots(currency)),
        # the buttons that belong to the windows are not used
        hidden=True,
    )


def _window(name: str, title: str, content: Markup) -> Markup:
    return element("div", dialog(title, title, content), data_tax_window=name)


def _tranche(currency: str) -> Markup:
    return markup(
        _values(
            "tranche-values",
            [
                ("security", labels.SECURITY),
                ("portfolio", labels.PORTFOLIO),
                ("acquired", labels.ACQUIRED),
                ("origin", labels.ORIGIN),
                ("shares", labels.SHARES),
                ("price", labels.BUY_PRICE),
                ("cost", labels.COST_WITH_FEES),
                ("earlier", labels.EARLIER_LUMP_SUMS),
            ],
        ),
        heading(labels.YEARS_HEADING, 3),
        paragraph(labels.YEARS_INTRODUCTION, muted=True),
        _table(
            "tranche-years",
            [
                Column(labels.BASE_RATE_OF),
                Column(labels.HELD_AT_THE_END),
                Column(labels.MONTHS, numeric=True),
                Column(labels.RECEIVED_IN),
                Column(with_currency(labels.LUMP_SUM, currency), numeric=True),
                Column(labels.PAID_IN),
                *(
                    Column(with_currency(label, currency), numeric=True)
                    for label in (labels.TAX_OWED, labels.TAX_PAID, labels.OPEN)
                ),
                Column(labels.PAYMENT),
            ],
        ),
        heading(labels.HISTORY_HEADING, 3),
        paragraph(labels.HISTORY_INTRODUCTION, muted=True),
        _table(
            "tranche-history",
            [
                Column(labels.DATE),
                Column(labels.TRANSACTION),
                Column(labels.PORTFOLIO),
                Column(labels.SHARES, numeric=True),
                Column(labels.SHARES_AFTERWARDS, numeric=True),
            ],
        ),
    )


def _payment(currency: str) -> Markup:
    return markup(
        # everything about the transaction, with the names that the shared "transaction_cells" gives them
        element("dl", class_="pp-key-values", data_tax_part="payment-values"),
        heading(labels.ASSIGN_HEADING, 3),
        paragraph(labels.ASSIGN_HINT, muted=True),
        element("div", data_tax_part="payment-parts"),
        element(
            "div",
            choice_list(),
            amount_field(),
            currency,
            button(labels.ADD, data_part="add"),
            message_place(),
            class_="tax-line",
            data_tax_part="payment-form",
        ),
    )


def _pots(currency: str) -> Markup:
    columns = [
        Column(labels.DATE),
        Column(labels.TYPE),
        Column(labels.SECURITY),
        *_amounts((labels.TAXABLE, labels.LOSS_POTS, labels.TAX_WITHOUT_ORDER), currency),
    ]

    return markup(
        _values("pots-values", [("bank", labels.BANK), ("year", labels.YEAR)]),
        # the script shows one of both: several banks abroad use their losses together
        _table(
            "pots-steps",
            [*columns, *_amounts((labels.COMPANY_LOSSES, labels.OTHER_LOSSES), currency)],
            paragraph(labels.POTS_WINDOW_INTRODUCTION, muted=True),
        ),
        _table("pots-share", columns, paragraph(labels.SHARE_WINDOW_INTRODUCTION, muted=True)),
    )


def _amounts(names: Sequence[str], currency: str) -> List[Column]:
    return [Column(with_currency(name, currency), numeric=True) for name in names]


def _values(name: str, values: Sequence[Tuple[str, str]]) -> Markup:
    """Names with a place for each value.

    :param values: how the script calls a value, and its name
    """
    return element(
        "div", key_values((label, element("span", data_part=key)) for key, label in values), data_tax_part=name
    )


def _table(name: str, columns: Sequence[Column], *above: Markup) -> Markup:
    return element("div", *above, scrolling(table(columns, [])), data_tax_part=name)
