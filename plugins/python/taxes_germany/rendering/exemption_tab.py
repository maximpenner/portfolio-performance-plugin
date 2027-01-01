"""The tab "Exemption Order": the amount a securities account has for each year, and what is used of it.

A last section adds up all securities accounts, and names those with an amount
in a year.

What it covers of each gain is in the tab "Taxable Events". The accounts are in
the order of every tab, and those abroad have the same table as those in
Germany. ``exemption_tab.js`` connects the fields with the entries; the figures
are written by ``figures.js``.
"""

from decimal import Decimal
from typing import Any, List

from parse import Portfolio
from render import Column, Formatter, Markup, element, markup, notice, section, table, text_input

from calculating import Results

from . import labels
from .figures import (
    account_id,
    accounts_in,
    figure,
    introduction,
    orders_id,
    pots_id,
    scrolling,
    sum_of,
    sums,
    with_currency,
)

# the figures of a year behind the order, see banksOf() and ordersOf() in banks.js
_FIGURES = (("exempted", labels.ORDER_USED), ("orderLeft", labels.ORDER_LEFT))


def exemption_tab(results: Results, this_year: int, formatter: Formatter) -> Markup:
    if not results.booking.steps:
        return notice(labels.NO_TRANSACTIONS)

    currency = results.currencies.base_currency

    years_of = {held.uuid: _years_of(results, held, this_year) for held in results.accounts}

    def account(held: Portfolio) -> Markup:
        now = pots_id(account_id(this_year, held.uuid))
        years = years_of[held.uuid]

        return section(
            markup(
                held.name,
                # one element: the line of a section leaves room between two
                element(
                    "span",
                    sums(
                        sum_of(labels.ORDER_USED_IN % this_year, now, "exempted", currency),
                        sum_of(labels.ORDER_LEFT, now, "orderLeft", currency),
                    ),
                    element("span", labels.SEPARATOR, labels.ABROAD, data_tax_abroad=held.uuid, hidden=True),
                    class_="pp-muted",
                ),
            ),
            scrolling(
                table(_columns(currency), [_year(year, account_id(year, held.uuid), formatter) for year in years])
            ),
        )

    every_year = sorted({year for years in years_of.values() for year in years}, reverse=True)

    return markup(
        introduction(labels.ORDERS_INTRODUCTION),
        *(account(held) for held in results.accounts),
        _together(every_year, this_year, currency),
    )


def _years_of(results: Results, held: Portfolio, this_year: int) -> List[int]:
    """The years of a securities account, the latest on top."""
    first_year = min(results.first_years[held.uuid], this_year)
    # a year that has not begun has a line in the tab "Taxable Events" if something is taxed in it
    later = [year for year, uuid in results.taxed_years if uuid == held.uuid and year > this_year]

    return [*sorted(later, reverse=True), *range(this_year, first_year - 1, -1)]


def _together(years: List[int], this_year: int, currency: str) -> Markup:
    """All securities accounts added up, year by year: a section of its own, set apart from theirs."""
    names = (("order", labels.ORDER_IN % this_year), *_FIGURES)
    now = orders_id(this_year)
    lines = [
        [year, *(figure(orders_id(year), key) for key, _ in names), accounts_in(orders_id(year))] for year in years
    ]

    return element(
        "div",
        section(
            markup(labels.ALL_ACCOUNTS, sums(*(sum_of(label, now, key, currency) for key, label in names))),
            scrolling(table([*_columns(currency), Column(labels.ACCOUNTS_IN_SUMS)], lines)),
        ),
        class_="tax-apart",
    )


def _columns(currency: str) -> List[Column]:
    names = [labels.EXEMPTION_ORDER, *(label for _, label in _FIGURES)]
    return [Column(labels.YEAR), *(Column(with_currency(name, currency), numeric=True) for name in names)]


def _year(year: int, name: str, formatter: Formatter) -> List[Any]:
    """
    :param name: of the securities account in this year, see potsId() in entries.js
    """
    order = text_input(
        numeric=True,
        placeholder=formatter.number(Decimal(0)),
        data_tax_order=name,
        aria_label="%s: %d" % (labels.EXEMPTION_ORDER, year),
    )

    return [year, order, *(figure(pots_id(name), key) for key, _ in _FIGURES)]
