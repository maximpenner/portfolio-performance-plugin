"""The tab "Loss Pots": the losses each bank sets off against gains, year by year.

``loss_pots_tab.js`` connects the fields with the entries, and shows the banks
and the years that exist.
"""

from decimal import Decimal
from typing import Any, Callable, List

from render import (
    Column,
    Formatter,
    Markup,
    button,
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
from .figures import abroad_id, account_id, figure, pots_id, scrolling, sum_of, sums, with_currency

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
    first_years = results.first_years

    def bank(key: str, name: str, first_year: int, id_of: Callable[[int], str]) -> Markup:
        years = range(min(first_year, this_year), this_year + 1)
        return section(
            markup(
                name,
                sums(
                    sum_of(labels.COMPANY_LOSSES, pots_id(id_of(this_year)), "company", currency),
                    sum_of(labels.OTHER_LOSSES, pots_id(id_of(this_year)), "other", currency),
                ),
            ),
            scrolling(table(_columns(currency), [_year(year, id_of(year), formatter) for year in years])),
            data_tax_bank=key,
        )

    return markup(
        paragraph(labels.LOSS_POTS_INTRODUCTION, muted=True),
        heading(labels.ENTRIES_HEADING, 2),
        key_values(labels.ENTRIES),
        *(
            bank(held.uuid, held.name, first_years[held.uuid], lambda year, uuid=held.uuid: account_id(year, uuid))
            for held in results.accounts
        ),
        # one tax return for all of them
        bank("abroad", labels.BANKS_ABROAD, min(first_years.values()), abroad_id),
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
