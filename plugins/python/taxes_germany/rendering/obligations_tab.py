"""The tab "Tax Obligations": the tax that is owed for each year, securities account and security.

``obligations_tab.js`` hides the years and the lines that say nothing, and
connects the fields with the entries.
"""

from decimal import Decimal
from typing import Any, List

from render import Column, Formatter, Markup, button, element, markup, notice, paragraph, section, table, text_input

from calculating import Results
from calculating.lump_sum import PortfolioYear, Reason, Row, Year

from . import labels
from .figures import (
    account_id,
    due,
    figure,
    scrolling,
    status,
    sum_of,
    sums,
    to_check,
    type_name,
    with_currency,
    with_tax_rate,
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
        paragraph(labels.OBLIGATIONS_INTRODUCTION, muted=True),
        with_tax_rate(labels.TAX_INTRODUCTION),
        paragraph(labels.ORDER_INTRODUCTION, muted=True),
        *(_year(year, currency, formatter) for year in years),
    )


def _year(year: Year, currency: str, formatter: Formatter) -> Markup:
    """A section: its line has what follows from the base rate and the sums, below it are the securities accounts."""
    name = year_id(year.year)

    return section(
        markup(
            "%s " % _course(year),
            sums(
                sum_of(labels.LUMP_SUM, name, "lumpSum", currency),
                sum_of(labels.EXEMPTION_ORDER, name, "exempted", currency),
                sum_of(labels.TAX_OWED, name, "tax", currency),
                *_hints(year),
            ),
            to_check(name),
        ),
        scrolling(
            table(
                [
                    Column(labels.PORTFOLIO_AND_SECURITY),
                    *(Column(with_currency(label, currency), numeric=True) for _, label in _FIGURES),
                    Column(labels.STATUS),
                    Column(""),
                    Column(labels.REMARK),
                ],
                [line for portfolio in year.portfolios for line in _account(year, portfolio, currency, formatter)],
                footer=[labels.TOTAL, *(figure(name, key) for key, _ in _FIGURES), "", "", ""],
            )
        ),
        data_tax_year=name,
    )


def _course(year: Year) -> str:
    """What follows from the base rate. It stays the same whatever is entered: only the sums behind it change."""
    # what cannot be calculated may be there
    is_without_gain = all(row.lump_sum == 0 for held in year.portfolios for row in held.rows)
    text = labels.COURSE_WITHOUT_GAIN if is_without_gain else labels.COURSE_OF_YEAR

    return text % {"year": year.year, "received": year.received_on.year, "return": year.return_paid_in}


def _hints(year: Year) -> List[Markup]:
    """Why a year has no Vorabpauschale, or that it is not over; none for any other."""
    if year.base_rate is None:
        return [markup(labels.REASON_LABELS[Reason.NO_BASE_RATE])]
    if year.base_rate <= 0:
        return [markup(labels.REASON_LABELS[Reason.NEGATIVE_BASE_RATE])]
    return [markup(labels.HINT_PRELIMINARY)] if year.is_preliminary else []


def _account(year: Year, portfolio: PortfolioYear, currency: str, formatter: Formatter) -> List[List[Any]]:
    """The line of the securities account with its sums, and one for each security below it."""
    name = account_id(year.year, portfolio.portfolio.uuid)

    return [
        [
            element(
                "div",
                element("strong", words(portfolio.portfolio.name)),
                element("div", due(name), class_="pp-muted tax-words"),
                data_tax_line=name,
            ),
            *(element("strong", figure(name, key)) for key, _ in _FIGURES),
            to_check(name),
            button(labels.RESET_ALL, title=labels.RESET_COUNTED_HINT, data_tax_reset_all=name),
            remark_field(name),
        ],
        *(_security(row, currency, formatter) for row in portfolio.rows),
    ]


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
            class_="tax-below",
            data_tax_line=row.id,
        ),
        *figures.values(),
        status(row.id),
        obligation_window(row, currency, formatter),
        remark_field(row.id),
    ]
