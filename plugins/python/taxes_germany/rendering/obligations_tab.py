"""The tab "Vorabpauschale": the tax that is owed for each year, securities account and security.

``obligations_tab.js`` hides the years and the lines that say nothing, and
connects the fields with the entries.
"""

from decimal import Decimal
from typing import Any, List

from render import Column, Formatter, Markup, button, element, markup, notice, section, table, text_input

from calculating import Results
from calculating.lump_sum import PortfolioYear, Reason, Row, Year

from . import labels
from .figures import (
    account_id,
    course_of,
    due,
    figure,
    introduction,
    scrolling,
    status,
    sum_of,
    sums,
    to_check,
    type_name,
    with_currency,
    words,
    year_id,
)
from .obligation_window import obligation_window
from .remarks import remark_field

# the steps from the Vorabpauschale to the tax: fields of a row in results.js, and of a total
_FIGURES = (
    ("lumpSum", labels.LUMP_SUM),
    ("taxable", labels.TAXABLE),
    ("losses", labels.LOSSES),
    ("exempted", labels.EXEMPTION_ORDER),
    ("tax", labels.TAX_OWED),
)
# those that can be seen without opening a section
_IN_THE_LINE = ("lumpSum", "exempted", "tax")


def obligations_tab(results: Results, formatter: Formatter) -> Markup:
    if not results.booking.steps:
        return notice(labels.NO_TRANSACTIONS)

    currency = results.currencies.base_currency
    # the latest on top
    years = results.lump_sum.years[::-1]
    if not years:
        return notice(labels.NO_HOLDINGS)

    return markup(
        # shown by obligations_tab.js if there is something to do
        notice("", kind="warning", data_tax_notice="attention", hidden=True),
        introduction(labels.OBLIGATIONS_INTRODUCTION),
        *(_year(year, currency, formatter) for year in years),
    )


def _year(year: Year, currency: str, formatter: Formatter) -> Markup:
    """A section: its line has what follows from the base rate and the sums, below it is one for each account."""
    name = year_id(year.year)

    return section(
        markup(
            "%s " % course_of(year),
            sums(*_sums(name, currency), *_hints(year)),
            to_check(name),
        ),
        *(_account(year, portfolio, currency, formatter) for portfolio in year.portfolios),
        data_tax_section=name,
    )


def _sums(name: str, currency: str) -> List[Markup]:
    """Of a year, or of a securities account in it."""
    return [sum_of(label, name, key, currency) for key, label in _FIGURES if key in _IN_THE_LINE]


def _hints(year: Year) -> List[Markup]:
    """Why a year has no Vorabpauschale, or that it is not over; none for any other."""
    if year.base_rate is None:
        return [markup(labels.REASON_LABELS[Reason.NO_BASE_RATE])]
    if year.base_rate <= 0:
        return [markup(labels.REASON_LABELS[Reason.NEGATIVE_BASE_RATE])]
    return [markup(labels.HINT_PRELIMINARY)] if year.is_preliminary else []


def _account(year: Year, portfolio: PortfolioYear, currency: str, formatter: Formatter) -> Markup:
    """A section too, because there can be hundreds of securities: its line has the sums, below it is each security."""
    name = account_id(year.year, portfolio.portfolio.uuid)

    return section(
        markup("%s " % portfolio.portfolio.name, sums(*_sums(name, currency)), to_check(name)),
        element("div", due(name), class_="pp-muted"),
        scrolling(
            table(
                [
                    Column(labels.SECURITY),
                    *(Column(with_currency(label, currency), numeric=True) for _, label in _FIGURES),
                    Column(labels.STATUS),
                    Column(""),
                    Column(labels.REMARK),
                ],
                [_security(row, currency, formatter) for row in portfolio.rows],
                footer=[
                    labels.TOTAL,
                    *(figure(name, key) for key, _ in _FIGURES),
                    "",
                    button(labels.RESET_ALL, title=labels.RESET_COUNTED_HINT, data_tax_reset_all=name),
                    remark_field(name),
                ],
            )
        ),
        data_tax_section=name,
    )


def _security(row: Row, currency: str, formatter: Formatter) -> List[Any]:
    figures = {key: figure(row.id, key) for key, _ in _FIGURES}
    # the only one of them that is entered
    figures["exempted"] = text_input(
        numeric=True,
        placeholder=formatter.number(Decimal(0)),
        data_tax_order=row.id,
        aria_label="%s: %s, %s, %d" % (labels.EXEMPTION_ORDER, row.security.name, row.portfolio.name, row.year),
    )

    return [
        element(
            "div",
            words(row.security.name),
            element("div", type_name(row.security), class_="pp-muted"),
            data_tax_line=row.id,
        ),
        *figures.values(),
        status(row.id),
        obligation_window(row, currency, formatter),
        remark_field(row.id),
    ]
