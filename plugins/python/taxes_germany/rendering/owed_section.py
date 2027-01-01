"""The part "Owed and paid" of the tab "Taxable Events": everything that is taxed, and what was paid for it.

Each year has a section for each securities account. Its first line is for the
losses from elsewhere that are entered for the year: they count from its start.
Then it has one for each Vorabpauschale whose virtual gain is made in that year,
and for each sale, dividend and interest, in the order in which a bank taxes
them. Its last line is for all of them. ``owed_section.js`` fills the places,
connects the fields with the entries, and hides the lines and the sections that
say nothing.
"""

from collections import defaultdict
from datetime import date
from typing import Any, Dict, List, Sequence, Set, Tuple, Union

from parse import Portfolio
from render import Column, Formatter, Markup, element, heading, markup, section, table, text_input
from render import transaction_cells as cells

from calculating import Results
from calculating.income import Income
from calculating.lump_sum import Row, rules
from calculating.sales import PastSale

from . import labels
from .figures import (
    account_id,
    events_id,
    external_id,
    figure,
    introduction,
    listed,
    owed_and_paid,
    scrolling,
    status,
    sums,
    to_check,
    with_currency,
    year_id,
    years_with_pots,
)
from .payment_form import payment_fields
from .remarks import remark_field

Taxed = Union[Row, PastSale, Income]



def owed_section(results: Results, this_year: int, formatter: Formatter) -> Markup:
    currency = results.currencies.base_currency
    with_pots = _with_pots(results, this_year)
    taxed = _taxed_of(results, with_pots)
    # the latest on top
    years = sorted({year for year, _ in taxed}, reverse=True)

    return markup(
        heading(labels.OWED_HEADING, 2),
        listed(
            "owed",
            labels.NOTHING_OWED,
            introduction(labels.OWED_INTRODUCTION),
            *(
                _year(
                    year,
                    [
                        _account(
                            year,
                            portfolio,
                            taxed[(year, portfolio.uuid)],
                            (year, portfolio.uuid) in with_pots,
                            currency,
                            formatter,
                        )
                        for portfolio in results.accounts
                        if (year, portfolio.uuid) in taxed
                    ],
                    currency,
                )
                for year in years
            ),
        ),
    )


def _with_pots(results: Results, this_year: int) -> Set[Tuple[int, str]]:
    """The years of each securities account that have a line in the tab "Loss Pots", see ``loss_pots_tab.py``."""
    return {
        (year, uuid)
        for uuid, first_year in results.first_years.items()
        for year in years_with_pots(first_year, this_year)
    }


def _taxed_of(results: Results, with_pots: Set[Tuple[int, str]]) -> Dict[Tuple[int, str], List[Taxed]]:
    """By the year in which it is taxed and by securities account, in the order of ``banks.js``.

    That is by day and, on the same day, the Vorabpauschale first, then dividends and interest. Every year with
    loss pots is one of them, also without any of these: losses from elsewhere can be entered for it.
    """
    found: Dict[Tuple[int, str], List[Taxed]] = defaultdict(list)

    for account in with_pots:
        found[account] = []
    for year in results.lump_sum.years:
        for held in year.portfolios:
            found[(year.received_on.year, held.portfolio.uuid)] += held.rows
    for event in (*results.income, *results.sales):
        # no losses were set off before the flat tax
        if event.transaction.date.year >= rules.FIRST_YEAR_OF_LOSSES:
            found[(event.transaction.date.year, _portfolio_of(event).uuid)].append(event)

    for taxed in found.values():
        taxed.sort(key=_day_of)
    return found


def _portfolio_of(event: Union[PastSale, Income]) -> Portfolio:
    return event.portfolio if isinstance(event, Income) else event.transaction.portfolio


def _day_of(taxed: Taxed) -> date:
    """Of a Vorabpauschale the day of the virtual gain."""
    return rules.received_on(taxed.year) if isinstance(taxed, Row) else taxed.transaction.date


def _is_expected(taxed: Taxed) -> bool:
    """A Vorabpauschale of the year that is not over: nothing was paid for it yet."""
    return isinstance(taxed, Row) and taxed.is_preliminary


def _year(year: int, accounts: List[Markup], currency: str) -> Markup:
    """A section: its line has the sums of the year."""
    name = events_id(year_id(year))
    # the virtual gain of the first Vorabpauschale is made in the year after it
    text = labels.OWED_OF_YEAR if year > rules.FIRST_YEAR else labels.OWED_WITHOUT_LUMP_SUM
    course = text % {"year": year, "before": year - 1, "return": year + 1}

    return section(markup("%s " % course, sums(*owed_and_paid(name, currency)), to_check(name)), *accounts)


def _account(
    year: int, portfolio: Portfolio, taxed: Sequence[Taxed], has_pots: bool, currency: str, formatter: Formatter
) -> Markup:
    """A section too: its line has the sums of the securities account, its last line is for all that is in it.

    :param has_pots: losses from elsewhere can be entered for the year
    """
    name = events_id(account_id(year, portfolio.uuid))
    amounts = (
        labels.TAXABLE, labels.COVERED_BY_LOSSES, labels.COVERED_BY_ORDER, labels.TAX_OWED, labels.TAX_PAID,
    )  # fmt: skip

    return section(
        markup("%s " % portfolio.name, sums(*owed_and_paid(name, currency)), to_check(name)),
        scrolling(
            table(
                [
                    Column(labels.DATE),
                    Column(labels.TAXED),
                    *(Column(with_currency(label, currency), numeric=True) for label in amounts),
                    Column(with_currency(labels.OPEN, currency), numeric=True),
                    Column(labels.STATUS),
                    Column(with_currency(labels.PAID_FROM, currency)),
                    Column(labels.REFERENCE),
                    Column(with_currency(labels.AMOUNT, currency)),
                    Column(""),
                    Column(labels.REMARK),
                ],
                [
                    # they count from the start of the year
                    *([_external(year, portfolio)] if has_pots else []),
                    *(_line(one, formatter) for one in taxed),
                    _total(name, (portfolio.name, year), any(not _is_expected(one) for one in taxed)),
                ],
            )
        ),
    )


def _line(taxed: Taxed, formatter: Formatter) -> List[Any]:
    if isinstance(taxed, Row):
        # another amount of the Vorabpauschale is entered in the tab of its own
        name = [labels.LUMP_SUM_OF % taxed.year, taxed.security.name]
        about = labels.SEPARATOR.join([formatter.date(_day_of(taxed)), *name])
        # as long as its year runs, nothing is owed yet
        return _cells(taxed.id, formatter.date(_day_of(taxed)), name, about, can_be_paid=not taxed.is_preliminary)

    transaction = taxed.transaction
    name = [cells.kind(transaction), *([transaction.security.name] if transaction.security else [])]
    about = labels.SEPARATOR.join([formatter.date(transaction.date), *name])
    return _cells(transaction.uuid, formatter.date(transaction.date), name, about)


def _external(year: int, portfolio: Portfolio) -> List[Any]:
    """The losses from elsewhere of the year: nothing covers a loss, and no tax is owed for it. So only a remark."""
    about = labels.SEPARATOR.join([labels.EXTERNAL_LOSSES, portfolio.name, str(year)])
    return _cells(
        external_id(account_id(year, portfolio.uuid)),
        "",
        [labels.EXTERNAL_LOSSES],
        about,
        can_be_covered=False,
        can_be_paid=False,
    )


_FIELDS = {"losses": labels.COVERED_BY_LOSSES, "order": labels.COVERED_BY_ORDER}


def _field(part: str, about: str) -> Markup:
    """A field for one of the amounts of a line.

    :param part: how the script calls it
    :param about: the line, for who cannot see it
    """
    # the script writes what is calculated into an empty field: it counts without an entry
    return text_input(
        numeric=True,
        data_part=part,
        aria_label="%s: %s" % (_FIELDS[part], about),
        placeholder=labels.MISSING,
    )


def _cells(
    taxed_id: str, day: str, name: Sequence[str], about: str, can_be_covered: bool = True, can_be_paid: bool = True
) -> List[Any]:
    """
    :param taxed_id: ``Row.id``, the uuid of the transaction, or ``external_id``
    :param about: the line, as for ``_field``
    :param can_be_covered: what the losses and the exemption order cover of it can be entered
    :param can_be_paid: a payment can be added
    """
    return [
        day,
        element("span", labels.SEPARATOR.join(name), class_="tax-words", data_tax_owed=taxed_id),
        figure(taxed_id, "taxable"),
        *(
            [_field("losses", about), _field("order", about)]
            if can_be_covered
            else [figure(taxed_id, "losses"), figure(taxed_id, "exempted")]
        ),
        figure(taxed_id, "tax"),
        figure(taxed_id, "paid"),
        figure(taxed_id, "open"),
        status(taxed_id),
        _paid_from(),
        *(payment_fields() if can_be_paid else ("", "", "")),
        remark_field(taxed_id, about),
    ]


def _total(name: str, about: Tuple[str, int], can_be_paid: bool) -> List[Any]:
    """What is owed and paid for the securities account as a whole: a payment for it is split over the lines above.

    The script says whether it is what a tax return has of it.

    :param about: the securities account and the year
    """
    return [
        "",
        element("span", labels.TOTAL, class_="tax-words", data_tax_total=name),
        *(figure(name, key) for key in ("taxable", "losses", "exempted", "tax", "paid", "open")),
        element("span", "", class_="pp-chip", data_part="status"),
        _paid_from(),
        *(payment_fields() if can_be_paid else ("", "", "")),
        remark_field(name, *about),
    ]


def _paid_from() -> Markup:
    """The script writes a line for each cash account."""
    return element("div", data_part="paid-from")
