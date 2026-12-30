"""The tab "Sale Optimizer": which shares to sell when cash is needed, at prices to try out.

Which sale is the best depends on what is entered in the page. Here are the
fields and the places for the figures; ``optimizer_tab.js`` fills them.
"""

from decimal import Decimal
from typing import Any, List, Sequence, Tuple

from parse import Security
from render import (
    Column,
    Formatter,
    Markup,
    button,
    chip,
    element,
    fields,
    heading,
    markup,
    notice,
    paragraph,
    section,
    select,
    slider,
    table,
    text_input,
    tiles,
)

from calculating import Results

from . import labels
from .figures import scrolling, type_name, with_tax_rate, words

# of the slider for the market, up and down, in percent
_MARKET_LIMIT = 80

# the amounts of a sale: the fields of saleOf() in sale.js
_AMOUNTS = (
    ("proceeds", labels.SOLD_FOR),
    ("deducted", labels.LUMP_SUM),
    ("gain", labels.GAIN),
    ("taxable", labels.TAXABLE),
)


def optimizer_tab(results: Results, this_year: int, formatter: Formatter) -> Markup:
    if not results.booking.steps:
        return notice(labels.NO_TRANSACTIONS)
    if not results.portfolios:
        return notice(labels.NO_POSITIONS)

    return element(
        "div",
        paragraph(labels.OPTIMIZER_INTRODUCTION, muted=True),
        with_tax_rate(labels.OPTIMIZER_LOSSES),
        _fields(results, this_year, formatter),
        _single_securities(results.held_securities, formatter),
        heading(labels.RESULT_HEADING, 2),
        # filled and shown by the script: what is missing, and what kind of sale is the best one
        notice("", kind="warning", data_sale="warning", hidden=True),
        notice("", data_sale="verdict", hidden=True),
        tiles(
            [
                (labels.PAID_OUT, _cell("paidOut")),
                (labels.SOLD_FOR, _cell("proceeds")),
                (labels.GAIN, _cell("gain")),
                (labels.TAXABLE, _cell("taxable")),
                (labels.TAX, _cell("tax")),
                (labels.COMPANY_AFTERWARDS, _cell("company")),
                (labels.OTHER_AFTERWARDS, _cell("other")),
                (labels.ORDER_AFTERWARDS, _cell("order")),
            ]
        ),
        _sold(
            "securities",
            [
                Column(labels.SECURITY),
                Column(labels.SHARES_TO_SELL, numeric=True),
                Column(labels.SHARES_NOW, numeric=True),
                Column(labels.SIMULATED_PRICE, numeric=True),
            ],
        ),
        heading(labels.SOLD_TRANCHES_HEADING, 2),
        paragraph(labels.SOLD_TRANCHES_INTRODUCTION, muted=True),
        _sold(
            "tranches",
            [
                Column(labels.SECURITY),
                Column(labels.SELL_ORDER, numeric=True),
                Column(labels.ACQUIRED),
                Column(labels.COST_PER_SHARE, numeric=True),
                Column(labels.SHARES_SOLD, numeric=True),
                Column(labels.SHARES_LEFT, numeric=True),
            ],
        ),
        class_="tax-optimizer",
    )


def _cell(name: str) -> Markup:
    """A place for one figure of the sale: a field of the result of ``saleOf()`` in ``sale.js``."""
    return element("span", labels.MISSING, data_sale=name)


def _security_cell(security: Security, name: str) -> Markup:
    """A place for one figure of a security in the securities account that is chosen.

    :param name: "price" for the simulated price of one share, "value" or "gain" for all shares at this price
    """
    return element("span", labels.MISSING, data_sale_row=security.uuid, data_sale=name)


def _fields(results: Results, this_year: int, formatter: Formatter) -> Markup:
    currency = results.currencies.base_currency
    portfolio = select(
        [(held.portfolio.uuid, held.portfolio.name) for held in results.portfolios],
        id="tax-sale-portfolio",
        data_sale="portfolio",
    )
    cash = element("span", text_input(numeric=True, id="tax-sale-cash", data_sale="cash"), " ", currency)
    # of the bank of the securities account that is chosen: the script writes what was entered for it
    order = element(
        "span",
        text_input(numeric=True, placeholder=formatter.number(Decimal(0)), id="tax-sale-order", data_sale="order"),
        " ",
        currency,
    )
    market = element(
        "span",
        slider(0, -_MARKET_LIMIT, _MARKET_LIMIT, id="tax-sale-market", data_sale="market"),
        # the value of the slider, written by the script
        element("span", "", class_="tax-market-value", data_sale="market-value"),
        button(labels.RESET, data_sale="reset-market"),
        class_="tax-line",
    )
    # pressed and released by the script
    whole = button(labels.WHOLE_BUTTON, id="tax-sale-whole", data_sale="whole", aria_pressed="false")

    return fields(
        [
            ("tax-sale-portfolio", labels.PORTFOLIO, portfolio, labels.PORTFOLIO_HINT),
            ("tax-sale-cash", labels.CASH, cash, labels.CASH_HINT),
            ("tax-sale-order", labels.ORDER_OF_YEAR % this_year, order, labels.ORDER_OF_YEAR_HINT),
            ("tax-sale-market", labels.MARKET, market, labels.MARKET_HINT),
            ("tax-sale-whole", labels.WHOLE, whole, labels.WHOLE_HINT),
        ]
    )


def _single_securities(securities: Sequence[Security], formatter: Formatter) -> Markup:
    """A line for each security; the script shows those of the securities account that is chosen."""
    return section(
        markup(labels.SINGLE_HEADING, element("span", "", class_="pp-muted", data_sale="chosen")),
        paragraph(labels.SINGLE_INTRODUCTION, muted=True),
        scrolling(
            table(
                [
                    Column(labels.SECURITY),
                    Column(labels.LAST_KNOWN_PRICE, numeric=True),
                    Column(labels.PRICE_CHANGE),
                    Column(labels.SIMULATED_PRICE, numeric=True),
                    Column(labels.SIMULATED_VALUE, numeric=True),
                    Column(labels.GAIN, numeric=True),
                ],
                [_single_security(security, formatter) for security in securities],
            )
        ),
    )


def _single_security(security: Security, formatter: Formatter) -> List[Any]:
    return [
        markup(
            words(security.name),
            " ",
            chip(security.isin) if security.isin else "",
            element("div", type_name(security), class_="pp-muted"),
        ),
        _last_price(security, formatter),
        element(
            "span",
            text_input(
                numeric=True,
                data_sale="change",
                data_sale_security=security.uuid,
                aria_label="%s: %s" % (labels.PRICE_CHANGE, security.name),
            ),
            button(labels.RESET, title=labels.RESET_PRICE_HINT, data_sale="reset-change"),
            class_="tax-line",
        ),
        *(_security_cell(security, name) for name in ("price", "value", "gain")),
    ]


def _last_price(security: Security, formatter: Formatter) -> Markup:
    """The price, and its date below it."""
    last = security.last_price
    if last is None:
        return markup(labels.MISSING)

    return markup(
        "%s %s" % (formatter.plain(last.value), security.currency or ""),
        element("div", formatter.date(last.date), class_="pp-muted"),
    )


def _sold(name: str, columns: Sequence[Column]) -> Markup:
    """A table without its rows: the script writes one for each security, or each tranche, that is sold."""
    amounts: Tuple[Column, ...] = tuple(Column(label, numeric=True) for _, label in _AMOUNTS)

    return element(
        "div",
        scrolling(
            table(
                [*columns, *amounts],
                [],
                footer=[labels.TOTAL] + [""] * (len(columns) - 1) + [_cell(key) for key, _ in _AMOUNTS],
            )
        ),
        data_sale=name,
    )
