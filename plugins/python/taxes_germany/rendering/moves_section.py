"""The deliveries and transfers that do not say everything about the shares they move, with fields for the rest.

``moves_section.js`` connects the fields with the entries.
"""

from datetime import date
from typing import Any, List

from render import (
    Column,
    Formatter,
    Markup,
    button,
    element,
    heading,
    markup,
    paragraph,
    section,
    select,
    table,
    text_input,
)
from render import transaction_cells as cells

from calculating import Results
from calculating.tranches import Arrival, Choice, Departure

from . import labels
from .figures import introduction, open_again_notice, scrolling, with_currency, words

# picked for shares that were bought before their delivery; moves_section.js knows the name
_EARLIER = "earlier"


def moves_section(results: Results, formatter: Formatter) -> Markup:
    """Empty if the file has no such transaction."""
    if not results.arrivals and not results.departures:
        return markup()

    content: List[Markup] = [
        paragraph(labels.MOVES_INTRODUCTION, muted=True),
        open_again_notice(),
    ]

    if results.arrivals:
        content += [
            heading(labels.ARRIVALS_HEADING, 3),
            introduction(labels.ARRIVALS_INTRODUCTION),
            _arrivals(results.arrivals, results.currencies.base_currency, formatter),
        ]
    if results.departures:
        content += [heading(labels.DEPARTURES_HEADING, 3), paragraph(labels.DEPARTURES_INTRODUCTION, muted=True)]
        content += [_departure(departure, formatter) for departure in results.departures[::-1]]

    return section(labels.MOVES_HEADING, *content)


def _arrivals(arrivals: Any, currency: str, formatter: Formatter) -> Markup:
    return scrolling(
        table(
            [
                Column(labels.DATE),
                Column(labels.SECURITY),
                Column(labels.PORTFOLIO),
                Column(labels.SHARES, numeric=True),
                Column(labels.ARRIVAL_CHOICE),
                Column(labels.BOUGHT_ON),
                Column(with_currency(labels.COST_PER_SHARE, currency), numeric=True),
                Column(with_currency(labels.LUMP_SUM_PER_SHARE, currency), numeric=True),
            ],
            # the latest first
            [_arrival(arrival, formatter) for arrival in arrivals[::-1]],
        )
    )


def _arrival(arrival: Arrival, formatter: Formatter) -> List[Any]:
    transaction = arrival.transaction
    sources = [
        (
            source.uuid,
            labels.CAME_FROM % (source.portfolio.name, formatter.date(source.date), formatter.shares(source.shares)),
        )
        for source in arrival.sources[::-1]
    ]

    return [
        formatter.date(transaction.date),
        words(transaction.security.name),
        words(transaction.portfolio.name),
        formatter.shares(transaction.shares),
        select(
            [("", labels.BOUGHT_THAT_DAY), *sources, (_EARLIER, labels.BOUGHT_EARLIER)],
            data_tax_arrival=transaction.uuid,
            aria_label=labels.ARRIVAL_CHOICE,
        ),
        _day_field(transaction.date),
        text_input(numeric=True, data_part="cost", aria_label=labels.COST_PER_SHARE),
        text_input(numeric=True, data_part="lump-sums", aria_label=labels.LUMP_SUM_PER_SHARE),
    ]


def _day_field(latest: date) -> Markup:
    return element(
        "input",
        type="date",
        max=latest.isoformat(),
        class_="pp-input",
        data_part="on",
        aria_label=labels.BOUGHT_ON,
    )


def _departure(departure: Departure, formatter: Formatter) -> Markup:
    """Closed at first: only few transfers need an entry."""
    transaction = departure.transaction

    return section(
        labels.SEPARATOR.join(
            [
                formatter.date(transaction.date),
                cells.kind(transaction),
                transaction.security.name,
                cells.portfolio(transaction),
                labels.SHARES_HELD % formatter.shares(transaction.shares),
            ]
        ),
        scrolling(
            table(
                [
                    Column(labels.ACQUIRED),
                    Column(labels.HELD_BEFORE, numeric=True),
                    Column(labels.TAKEN, numeric=True),
                    Column(labels.TAKEN_IN_FACT, numeric=True),
                ],
                [_choice(transaction.uuid, choice, formatter) for choice in departure.choices],
            )
        ),
        button(labels.RESET, data_tax_reset=transaction.uuid),
    )


def _choice(transfer: str, choice: Choice, formatter: Formatter) -> List[Any]:
    return [
        formatter.date(choice.acquired),
        formatter.shares(choice.held),
        formatter.shares(choice.taken),
        text_input(
            numeric=True,
            data_tax_departure=transfer,
            data_tax_purchase=choice.acquisition.uuid,
            data_tax_held=str(choice.held),
            aria_label=labels.TAKEN_IN_FACT,
        ),
    ]
