"""The tab "Loss Pots": the losses each securities account has, year by year, and how much of them was used.

What they cover of each gain is in the tab "Taxable Events". The accounts are in
the order of every tab, and those abroad have the same table as those in
Germany. A last section adds up all securities accounts, and names those with
an amount in a year. ``loss_pots_tab.js`` connects the fields with the entries,
and says which account is abroad.
"""

from decimal import Decimal
from typing import Any, Iterable, List

from parse import Portfolio
from render import (
    Column,
    Formatter,
    Markup,
    button,
    element,
    heading,
    key_values,
    markup,
    notice,
    section,
    table,
    text_input,
)

from calculating import Results

from . import labels
from .figures import (
    account_id,
    accounts_in,
    figure,
    introduction,
    pots_id,
    scrolling,
    sum_of,
    sums,
    with_currency,
    year_id,
    years_with_pots,
)
from .remarks import remark_field

# The columns of a year, pot by pot: what is entered for it, see potsOf() in entries.js, and its figures, see
# banksOf() in banks.js
_ENTERED = "entered"
_FIGURE = "figure"
_COLUMNS = (
    (_ENTERED, "company", labels.COMPANY_AT_START),
    (_FIGURE, "companyNew", labels.COMPANY_NEW),
    (_FIGURE, "companyUsed", labels.COMPANY_USED),
    (_FIGURE, "company", labels.COMPANY_AT_END),
    (_ENTERED, "other", labels.OTHER_AT_START),
    (_ENTERED, "external", labels.EXTERNAL_LOSSES),
    (_FIGURE, "otherNew", labels.OTHER_NEW),
    (_FIGURE, "otherUsed", labels.OTHER_USED),
    (_FIGURE, "other", labels.OTHER_AT_END),
)
# of all securities accounts together nothing is entered: the figures of these columns, see potsOf() in banks.js
_ENTERED_IN_ALL = {"company": "companyStart", "other": "otherStart", "external": "external"}


def loss_pots_tab(results: Results, this_year: int, formatter: Formatter) -> Markup:
    if not results.booking.steps:
        return notice(labels.NO_TRANSACTIONS)

    currency = results.currencies.base_currency

    def years_of(held: Portfolio) -> List[int]:
        """Of a securities account, the latest on top: the next year, with what is carried into it."""
        return list(reversed(years_with_pots(results.first_years[held.uuid], this_year)))

    def account(held: Portfolio) -> Markup:
        now = pots_id(account_id(this_year, held.uuid))
        years = years_of(held)

        return section(
            markup(
                held.name,
                # one element: the line of a section leaves room between two
                element(
                    "span",
                    _left(now, currency),
                    element("span", labels.SEPARATOR, labels.ABROAD, data_tax_abroad=held.uuid, hidden=True),
                    class_="pp-muted",
                ),
            ),
            scrolling(
                table(
                    [Column(labels.YEAR), *_columns(currency), Column(""), Column(labels.REMARK)],
                    [_year(year, held, formatter) for year in years],
                )
            ),
        )

    return markup(
        introduction(labels.LOSS_POTS_INTRODUCTION),
        heading(labels.ENTRIES_HEADING, 2),
        key_values(labels.ENTRIES),
        *(account(held) for held in results.accounts),
        # every year that one of them has
        _together(
            sorted({year for held in results.accounts for year in years_of(held)}, reverse=True),
            pots_id(year_id(this_year)),
            currency,
        ),
    )


def _left(name: str, currency: str) -> Markup:
    """What is left in both pots, in the line of a section."""
    return sums(
        sum_of(labels.COMPANY_LOSSES, name, "company", currency), sum_of(labels.OTHER_LOSSES, name, "other", currency)
    )


def _columns(currency: str) -> List[Column]:
    return [Column(with_currency(label, currency), numeric=True) for _, _, label in _COLUMNS]


def _together(years: Iterable[int], now: str, currency: str) -> Markup:
    """All securities accounts added up, year by year: a section of its own, set apart from theirs."""
    names = [_ENTERED_IN_ALL[key] if kind == _ENTERED else key for kind, key, _ in _COLUMNS]

    def line(year: int) -> List[Any]:
        name = pots_id(year_id(year))
        return [
            year,
            *(figure(name, key) for key in names),
            accounts_in(name),
            remark_field(name, labels.ALL_ACCOUNTS, year),
        ]

    columns = [Column(labels.YEAR), *_columns(currency), Column(labels.ACCOUNTS_IN_SUMS), Column(labels.REMARK)]

    return element(
        "div",
        section(
            markup(labels.ALL_ACCOUNTS, _left(now, currency)),
            scrolling(table(columns, [line(year) for year in years])),
        ),
        class_="tax-apart",
    )


def _year(year: int, held: Portfolio, formatter: Formatter) -> List[Any]:
    # of its loss pots, see potsId() in entries.js
    name = account_id(year, held.uuid)

    def field(key: str, label: str) -> Markup:
        return text_input(
            numeric=True,
            # the script writes the losses that were carried over: they count without an entry
            placeholder=formatter.number(Decimal(0)),
            data_part=key,
            aria_label="%s: %d" % (label, year),
        )

    return [
        year,
        *(field(key, label) if kind == _ENTERED else figure(pots_id(name), key) for kind, key, label in _COLUMNS),
        button(labels.DETAILS, data_tax_pots=name),
        remark_field(pots_id(name), held.name, year),
    ]
