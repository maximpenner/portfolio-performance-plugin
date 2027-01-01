"""The tab "Vorabpauschale": how much it is for each year, securities account and security.

Beside it is what is taxable of it, and the tax on that. Another amount can be
entered for each of the three: it counts in place of the calculated one. What
the losses and the exemption order cover of it, and the tax that is left, are in
the tab "Taxable Events". ``obligations_tab.js`` hides the years and the lines
that say nothing, and connects the fields with the entries.
"""

from typing import Any, List

from render import Column, Formatter, Markup, element, markup, notice, section, table, text_input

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

# fields of a row in results.js, and of a total: what counts
_FIGURES = (("lumpSum", labels.LUMP_SUM), ("taxable", labels.TAXABLE))


# the amounts of a security in the table
_COLUMNS = (
    labels.LUMP_SUM, labels.LUMP_SUM_OVERWRITE, labels.TAXABLE, labels.TAXABLE_OVERWRITE,
    labels.TAX_OWED, labels.TAX_OWED_OVERWRITE,
)  # fmt: skip


def obligations_tab(results: Results, formatter: Formatter) -> Markup:
    if not results.booking.steps:
        return notice(labels.NO_TRANSACTIONS)

    currency = results.currencies.base_currency
    # the latest on top
    years = results.lump_sum.years[::-1]
    if not years:
        return notice(labels.NO_HOLDINGS)

    return markup(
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
    return [sum_of(label, name, key, currency) for key, label in _FIGURES]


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
                    *(Column(with_currency(label, currency), numeric=True) for label in _COLUMNS),
                    Column(""),
                    Column(labels.REMARK),
                ],
                [_security(row, currency, formatter) for row in portfolio.rows],
                footer=[
                    labels.TOTAL,
                    figure(name, "estimated"),
                    # written by the script once an amount is entered: what counts of all of them
                    element("span", "", data_tax_counted_total=name),
                    figure(name, "estimatedTaxable"),
                    element("span", "", data_tax_counted_taxable_total=name),
                    figure(name, "estimatedTax"),
                    element("span", "", data_tax_counted_tax_total=name),
                    "",
                    remark_field(name, labels.LUMP_SUM_OF % year.year, portfolio.portfolio.name),
                ],
            )
        ),
        data_tax_section=name,
    )


def _security(row: Row, currency: str, formatter: Formatter) -> List[Any]:
    return [
        element(
            "div",
            words(row.security.name),
            element(
                "div",
                type_name(row.security),
                " ",
                # the script says what is special about the calculation, if anything is
                element("span", "", class_="pp-chip", data_tax_calculation=row.id, hidden=True),
                class_="pp-muted",
            ),
            data_tax_line=row.id,
        ),
        # the calculated amount, and the field for another one: it stays empty if that one is right. The same for
        # what is taxable of it and for the tax on that: the three fields keep one entry, see obligations_tab.js
        figure(row.id, "estimated"),
        text_input(
            numeric=True,
            data_tax_counted=row.id,
            aria_label="%s: %s" % (labels.LUMP_SUM_OVERWRITE, row.security.name),
        ),
        figure(row.id, "estimatedTaxable"),
        text_input(
            numeric=True,
            data_tax_counted_taxable=row.id,
            aria_label="%s: %s" % (labels.TAXABLE_OVERWRITE, row.security.name),
        ),
        # on all that is taxable: what the losses and the exemption order cover is in another tab
        figure(row.id, "estimatedTax"),
        text_input(
            numeric=True,
            data_tax_counted_tax=row.id,
            aria_label="%s: %s" % (labels.TAX_OWED_OVERWRITE, row.security.name),
        ),
        obligation_window(row, currency, formatter),
        remark_field(row.id, labels.LUMP_SUM_OF % row.year, row.security.name),
    ]
