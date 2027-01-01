"""The tab "Tranches": those of every security in every securities account, what they carry and are worth."""

from typing import Any, Dict, List

from render import Column, Formatter, Markup, button, chip, element, markup, notice, paragraph, section, table, tiles

from calculating import HeldPortfolio, HeldPosition, Results
from calculating.lots import Lot

from . import labels
from .figures import (
    HELD,
    PRICE_DECIMALS,
    figure,
    introduction,
    scrolling,
    sum_of,
    sums,
    tranche_id,
    type_name,
    with_currency,
)
from .moves_section import moves_section
from .page_data import lot_id, position_id
from .remarks import remark_field

# what the shares cost and are worth, and what they carry: the fields of valueOf() and carriedBy() in tranches.js
_FIGURES = {
    "cost": labels.COST,
    "value": labels.VALUE_NOW,
    "changePercent": labels.CHANGE_PERCENT,
    "deducted": labels.LUMP_SUM,
    "gain": labels.GAIN,
    "tax": labels.TAX_NOW,
    "paid": labels.LUMP_SUM_TAX_PAID,
    "open": labels.LUMP_SUM_TAX_OPEN,
    # of the running year
    "expected": labels.LUMP_SUM_TAX_EXPECTED,
}
# of all securities together. The tax on a sale is not among them: a loss on stocks lowers no other tax
_TILES = ("value", "cost", "deducted", "gain", "paid", "open", "expected")
_NOT_AN_AMOUNT = ("changePercent",)


def tranches_tab(results: Results, this_year: int, formatter: Formatter) -> Markup:
    if not results.booking.steps:
        return notice(labels.NO_TRANSACTIONS)

    currency = results.currencies.base_currency
    names = {**_FIGURES, "expected": _FIGURES["expected"] % this_year}

    return markup(
        introduction(labels.TRANCHES_INTRODUCTION),
        _failed_checks(results),
        tiles((with_currency(names[key], currency), figure(HELD, key)) for key in _TILES)
        if results.portfolios
        else notice(labels.NO_POSITIONS),
        *(_portfolio(held, names, currency, formatter) for held in results.portfolios),
        moves_section(results, formatter),
    )


def _failed_checks(results: Results) -> Markup:
    """Says that the tranches do not add up; nothing if they do. The tab "Checks" has the result of every check."""
    if not (results.failed_steps or results.failed_comparisons):
        return markup()

    steps = len(results.booking.steps)
    return notice(
        labels.CHECKS_FAILED
        % (results.failed_steps, steps, results.failed_comparisons, len(results.comparisons), labels.TAB_CHECKS),
        kind="error",
    )


def _portfolio(held: HeldPortfolio, names: Dict[str, str], currency: str, formatter: Formatter) -> Markup:
    """
    :param names: of the figures
    """
    count = len(held.positions)

    return section(
        markup(
            held.portfolio.name,
            element("span", labels.ONE_SECURITY if count == 1 else labels.SECURITIES % count, class_="pp-muted"),
        ),
        *(_position(position, names, currency, formatter) for position in held.positions),
    )


def _position(held: HeldPosition, names: Dict[str, str], currency: str, formatter: Formatter) -> Markup:
    security = held.security
    total = position_id(held.portfolio, security)
    count = len(held.lots)

    return section(
        markup(
            security.name,
            chip(security.isin) if security.isin else "",
            sums(
                markup(labels.ONE_TRANCHE if count == 1 else labels.TRANCHES % count),
                markup(labels.SHARES_HELD % formatter.shares(held.position.shares)),
                sum_of(labels.GAIN, total, "gain", currency),
            ),
        ),
        paragraph(type_name(security), labels.SEPARATOR, _last_price(held, formatter), muted=True),
        scrolling(
            table(
                [
                    Column(labels.SELL_ORDER, numeric=True),
                    Column(labels.ACQUIRED),
                    Column(labels.SHARES, numeric=True),
                    Column(with_currency(labels.COST_PER_SHARE, currency), numeric=True),
                    *(Column(_heading(key, name, currency), numeric=True) for key, name in names.items()),
                    # the button that opens the window of the tranche
                    Column(""),
                    Column(labels.REMARK),
                ],
                [_lot(held, number, lot, formatter) for number, lot in enumerate(held.lots, start=1)],
                footer=[
                    labels.TOTAL,
                    "",
                    formatter.shares(held.position.shares),
                    "",
                    *(figure(total, key) for key in names),
                    "",
                    "",
                ],
            )
        ),
    )


def _heading(key: str, name: str, currency: str) -> str:
    """The longest word can be divided: a column gets no narrower than that, and the table has many."""
    label = name if key in _NOT_AN_AMOUNT else with_currency(name, currency)
    return label.replace(labels.LUMP_SUM, labels.LUMP_SUM_DIVIDED)


def _last_price(held: HeldPosition, formatter: Formatter) -> str:
    last = held.security.last_price
    if last is None:
        return labels.NO_LAST_PRICE

    price = "%s %s" % (formatter.plain(last.value), held.security.currency or "")
    return labels.LAST_PRICE % (price.strip(), formatter.date(last.date))


def _lot(held: HeldPosition, number: int, lot: Lot, formatter: Formatter) -> List[Any]:
    name = lot_id(held, number)

    return [
        number,
        formatter.date(lot.tranche.acquired),
        formatter.shares(lot.shares),
        labels.MISSING if lot.cost is None else formatter.number(lot.cost, PRICE_DECIMALS),
        *(figure(name, key) for key in _FIGURES),
        button(labels.DETAILS, data_tax_tranche=name),
        remark_field(
            tranche_id(lot.part.acquisition.uuid), held.security.name, formatter.date(lot.tranche.acquired)
        ),
    ]
