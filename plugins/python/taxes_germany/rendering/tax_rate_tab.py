"""The tab "Tax Rate": the tax rate, and the base rate of a year for which ``rules.py`` has none yet.

``tax_rate_tab.js`` connects the fields with the entries.
"""

from decimal import Decimal
from typing import Any, Tuple

from render import Formatter, Markup, button, element, fields, markup, notice, paragraph, text_input

from calculating import Results
from calculating.lump_sum import rules

from . import labels
from .figures import open_again_notice

# each gets a button; the first one counts until another one is entered
_TAX_RATES = (rules.TAX_RATE, rules.TAX_RATE_CHURCH_8, rules.TAX_RATE_CHURCH_9, Decimal(0))


def tax_rate_tab(results: Results, this_year: int, formatter: Formatter) -> Markup:
    if not results.booking.steps:
        return notice(labels.NO_TRANSACTIONS)

    without = rules.years_without_base_rate(this_year)
    return markup(
        paragraph(labels.TAX_RATE_INTRODUCTION, muted=True),
        open_again_notice() if without else "",
        fields([_tax_rate(formatter), *(_base_rate(year) for year in without)]),
    )


def _tax_rate(formatter: Formatter) -> Tuple[Any, ...]:
    def in_percent(rate: Decimal) -> str:
        """As it stands in the field."""
        return formatter.plain(rate * 100, fewest=0)

    field_id = "tax-rate"
    field = element(
        "span",
        text_input(value=in_percent(_TAX_RATES[0]), numeric=True, id=field_id, data_tax_part="tax-rate"),
        # each enters its rate; the script shows the one pressed that counts
        *(
            button(
                labels.TAX_RATE_BUTTON % in_percent(rate),
                data_tax_percent=(rate * 100).normalize(),
                aria_pressed="false",
            )
            for rate in _TAX_RATES
        ),
        class_="tax-line",
    )
    return field_id, labels.TAX_RATE, field, labels.TAX_RATE_HINT % tuple(in_percent(rate) for rate in _TAX_RATES)


def _base_rate(year: int) -> Tuple[Any, ...]:
    field_id = "tax-base-rate-%d" % year
    field = text_input(numeric=True, placeholder=labels.MISSING, id=field_id, data_tax_base_rate=year)
    return field_id, labels.BASE_RATE_IN_PERCENT % year, field, labels.BASE_RATE_HINT
