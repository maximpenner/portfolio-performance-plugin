"""The tab "Instructions": what the Vorabpauschale is, when it is taxed, and how to use the plugin.

Only what is needed for that. Everything else is in ``docs/`` of the plugin.
"""

from decimal import Decimal
from typing import Any, List, Optional

from render import Column, Formatter, Markup, element, key_values, markup, paragraph, section, table

from calculating import Results
from calculating.lump_sum import rules

from . import labels
from .figures import scrolling


def instructions_tab(results: Results, formatter: Formatter) -> Markup:
    return markup(
        section(labels.LUMP_SUM_HEADING, paragraph(labels.LUMP_SUM_EXPLAINED), key_values(labels.LUMP_SUM_RULES)),
        section(labels.TIMING_HEADING, paragraph(labels.TIMING_EXPLAINED), _years(results, formatter)),
        section(labels.EXAMPLE_HEADING, key_values(labels.EXAMPLE)),
        section(labels.USE_HEADING, paragraph(labels.USE_EXPLAINED), key_values(labels.USE)),
        section(labels.ASSIGNING_HEADING, key_values(labels.ASSIGNING)),
        section(labels.MARGIN_HEADING, paragraph(labels.MARGIN_EXPLAINED), key_values(labels.MARGIN)),
    )


def _years(results: Results, formatter: Formatter) -> Markup:
    """What follows from the base rate of each year, the latest on top."""
    return scrolling(
        table(
            [
                Column(labels.GAIN_OF),
                Column(labels.BASE_RATE, numeric=True),
                Column(labels.RECEIVED_ON),
                Column(labels.PAID_IN_GERMANY),
                Column(labels.PAID_ABROAD),
            ],
            [
                [element("strong", year), *_what_follows(year, rate, formatter)]
                for year, rate in sorted(results.base_rates.items(), reverse=True)
            ],
        )
    )


def _what_follows(year: int, rate: Optional[Decimal], formatter: Formatter) -> List[Any]:
    """The base rate, the day of the virtual gain, and when the tax on it is paid."""
    if rate is None:
        return [labels.MISSING, labels.RATE_NOT_KNOWN, labels.MISSING, labels.MISSING]
    if rate <= 0:
        return [formatter.percent(rate), labels.NO_VIRTUAL_GAIN, labels.MISSING, labels.MISSING]

    received = rules.received_on(year)
    return [
        formatter.percent(rate),
        formatter.date(received),
        labels.TAKEN_BY_BANK % received.year,
        labels.WITH_RETURN % (rules.return_paid_in(year), received.year),
    ]
