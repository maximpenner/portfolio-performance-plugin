"""The tab "Loss Pots": the losses set off against gains, for each securities account year by year.

The accounts are in the order of every tab, and those abroad have the same table
as those in Germany. ``loss_pots_tab.js`` connects the fields with the entries,
and says which account is abroad.
"""

from decimal import Decimal
from typing import Any, List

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
    paragraph,
    section,
    table,
    text_input,
)

from calculating import Results

from . import labels
from .figures import account_id, figure, pots_id, scrolling, sum_of, sums, with_currency

# what is entered for a year, see potsOf() in entries.js
_AT_START = (("company", labels.COMPANY_AT_START), ("other", labels.OTHER_AT_START))
_IN_YEAR = (("external", labels.EXTERNAL_LOSSES),)

# the figures of a year, see banksOf() in banks.js
_GAINS = (("companyGains", labels.COMPANY_GAINS), ("otherGains", labels.OTHER_GAINS))
_AT_END = (("tax", labels.TAX_WITHOUT_ORDER), ("company", labels.COMPANY_AT_END), ("other", labels.OTHER_AT_END))


def loss_pots_tab(results: Results, this_year: int, formatter: Formatter) -> Markup:
    if not results.booking.steps:
        return notice(labels.NO_TRANSACTIONS)

    currency = results.currencies.base_currency

    def account(held: Portfolio) -> Markup:
        now = pots_id(account_id(this_year, held.uuid))
        first_year = min(results.first_years[held.uuid], this_year)
        # the latest on top
        years = range(this_year, first_year - 1, -1)

        return section(
            markup(
                held.name,
                # one element: the line of a section leaves room between two
                element(
                    "span",
                    sums(
                        sum_of(labels.COMPANY_LOSSES, now, "company", currency),
                        sum_of(labels.OTHER_LOSSES, now, "other", currency),
                    ),
                    element("span", labels.SEPARATOR, labels.ABROAD, data_tax_abroad=held.uuid, hidden=True),
                    class_="pp-muted",
                ),
            ),
            scrolling(
                table(_columns(currency), [_year(year, account_id(year, held.uuid), formatter) for year in years])
            ),
        )

    return markup(
        paragraph(labels.LOSS_POTS_INTRODUCTION, muted=True),
        heading(labels.ENTRIES_HEADING, 2),
        key_values(labels.ENTRIES),
        *(account(held) for held in results.accounts),
    )


def _columns(currency: str) -> List[Column]:
    names = [label for _, label in (*_AT_START, *_GAINS, *_IN_YEAR, *_AT_END)]
    return [
        Column(labels.YEAR),
        *(Column(with_currency(name, currency), numeric=True) for name in names),
        Column(""),
    ]


def _year(year: int, name: str, formatter: Formatter) -> List[Any]:
    """
    :param name: of the loss pots of this year, see potsId() in entries.js
    """

    def field(key: str, label: str) -> Markup:
        return text_input(
            numeric=True,
            # the script writes the losses that were carried over: they count without an entry
            placeholder=formatter.number(Decimal(0)),
            data_part=key,
            aria_label="%s: %d" % (label, year),
        )

    def figures(*names: Any) -> List[Markup]:
        return [figure(pots_id(name), key) for key, _ in names]

    return [
        year,
        *(field(*entry) for entry in _AT_START),
        *figures(*_GAINS),
        *(field(*entry) for entry in _IN_YEAR),
        *figures(*_AT_END),
        button(labels.DETAILS, data_tax_pots=name),
    ]
