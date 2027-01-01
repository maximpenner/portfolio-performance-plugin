"""The tab "Tax Rate": the two rates of the tax, and the base rate of a year for which ``rules.py`` has none yet.

``tax_rate_tab.js`` connects the fields with the entries.
"""

from decimal import Decimal
from typing import Any, Sequence, Tuple

from render import Formatter, Markup, button, element, fields, markup, notice, text_input

from calculating import Results
from calculating.lump_sum import rules

from . import labels
from .figures import introduction, open_again_notice

# Each rate has a field, by the name of its entry in entries.js. Each of its rates gets a button; the first one
# counts until another one is entered
_TAX_RATES = (
    ("flatTax", labels.FLAT_TAX, labels.FLAT_TAX_HINT, (rules.FLAT_TAX, Decimal(0))),
    ("surcharge", labels.SURCHARGE, labels.SURCHARGE_HINT, (rules.SOLIDARITY_SURCHARGE, Decimal(0))),
)


def tax_rate_tab(results: Results, this_year: int, formatter: Formatter) -> Markup:
    if not results.booking.steps:
        return notice(labels.NO_TRANSACTIONS)

    without = rules.years_without_base_rate(this_year)
    return markup(
        introduction(labels.TAX_RATE_INTRODUCTION),
        open_again_notice() if without else "",
        fields([*(_tax_rate(formatter, *rate) for rate in _TAX_RATES), *(_base_rate(year) for year in without)]),
    )


def _tax_rate(formatter: Formatter, name: str, label: str, hint: str, rates: Sequence[Decimal]) -> Tuple[Any, ...]:
    def in_percent(rate: Decimal) -> str:
        """As it stands in the field."""
        return formatter.plain(rate * 100, fewest=0)

    field_id = "tax-rate-%s" % name
    field = element(
        "span",
        text_input(value=in_percent(rates[0]), numeric=True, id=field_id, data_tax_rate_of=name),
        # each enters its rate; the script shows the one pressed that counts
        *(
            button(
                labels.TAX_RATE_BUTTON % in_percent(rate),
                data_tax_percent=(rate * 100).normalize(),
                aria_pressed="false",
            )
            for rate in rates
        ),
        class_="tax-line",
    )
    return field_id, label, field, hint % tuple(in_percent(rate) for rate in rates)


def _base_rate(year: int) -> Tuple[Any, ...]:
    field_id = "tax-base-rate-%d" % year
    field = text_input(numeric=True, placeholder=labels.MISSING, id=field_id, data_tax_base_rate=year)
    return field_id, labels.BASE_RATE_IN_PERCENT % year, field, labels.BASE_RATE_HINT
