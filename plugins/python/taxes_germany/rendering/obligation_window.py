"""The window of a security in a securities account for one year: what can be entered, and how its tax is calculated.

``obligations_tab.js`` connects the fields with the entries.
"""

from typing import List

from render import Formatter, Markup, button, dialog, element, fields, key_values, paragraph, text_input

from calculating.lump_sum import Row

from . import labels
from .figures import paid_in, received_in, type_name, with_currency
from .lump_sum_math import lump_sum_math


def obligation_window(row: Row, currency: str, formatter: Formatter) -> Markup:
    """The button that opens it."""
    return dialog(
        labels.DETAILS,
        labels.OBLIGATION_WINDOW % (row.security.name, row.year),
        key_values(
            [
                (labels.PORTFOLIO, row.portfolio.name),
                (labels.FUND_TYPE, type_name(row.security)),
                (labels.HELD_SHARES % row.year, formatter.shares(row.shares)),
                (labels.RECEIVED_IN, received_in(row.id)),
                (labels.PAID_IN, paid_in(row.id)),
            ]
        ),
        _counted(row, currency, formatter),
        paragraph(" ".join(_hints(row)), muted=True),
        lump_sum_math(row, currency, formatter),
    )


def _counted(row: Row, currency: str, formatter: Formatter) -> Markup:
    """The field with what counts: the calculated amount until another one is entered."""
    field_id = "tax-counted-%s" % row.id
    calculated = "" if row.lump_sum is None else formatter.number(row.lump_sum)

    field = element(
        "span",
        text_input(
            value=calculated, numeric=True, placeholder=labels.MISSING, id=field_id, data_part="counted"
        ),
        button(labels.ZERO, title=labels.ZERO_HINT, data_part="zero"),
        button(labels.RESET, title=labels.RESET_COUNTED_HINT, data_part="reset"),
        class_="tax-line",
        data_tax_counted=row.id,
    )
    return fields([(field_id, with_currency(labels.COUNTED, currency), field, labels.COUNTED_HINT)])


def _hints(row: Row) -> List[str]:
    hints = [labels.REASON_LABELS[row.per_share.reason]]

    if row.lump_sum and row.is_reduced:
        hints.append(labels.HINT_REDUCED)
    if row.is_preliminary:
        hints.append(labels.HINT_PRELIMINARY)
    if row.has_incomplete_distributions:
        hints.append(labels.HINT_INCOMPLETE_DISTRIBUTIONS)
    hints.append(labels.HINT_SET_OFF)

    return [hint for hint in hints if hint]
