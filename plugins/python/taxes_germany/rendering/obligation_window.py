"""The window of a security in a securities account for one year: how its Vorabpauschale and its tax are calculated."""

from typing import List

from render import Formatter, Markup, dialog, key_values, paragraph

from calculating.lump_sum import Row

from . import labels
from .figures import paid_in, received_in, type_name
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
        paragraph(" ".join(_hints(row)), muted=True),
        lump_sum_math(row, currency, formatter),
    )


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
