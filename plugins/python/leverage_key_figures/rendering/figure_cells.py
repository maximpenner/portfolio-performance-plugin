"""The cells that ``figure_cells.js`` fills, and the data it works with.

Every figure of the page depends on what is entered in it. ``margin.js`` in
``calculating`` does the arithmetic and ``figure_cells.js`` writes the
results into the cells made here.
"""

from decimal import Decimal
from pathlib import Path
from typing import Any, Dict

from parse import Format
from render import Formatter, Markup, element, json_block

from calculating import Account

from . import labels

_FOLDER = Path(__file__).resolve().parent

# id of the element with the data
DATA_ID = "leverage-figure-data"

# the rows of figures: the account as entered, and after the fall of prices entered
ROW_NOW = "now"
ROW_AFTER_FALL = "after-fall"

# the notices
NOTICE_NOT_KEPT = "not-kept"
NOTICE_NO_RESULT = "no-result"
# the states of stateOf() in margin.js that have a notice
NOTICE_SOLD = "sold"
NOTICE_WARNED = "warned"
NOTICE_BLOCKED = "blocked"

# the charts
CHART_PARTS = "parts"
CHART_LIQUIDITY = "liquidity"
CHART_LEVERAGE = "leverage"


def figure_cell(row: str, field: str) -> Markup:
    """A place for one figure of a row.

    :param row: ``ROW_NOW`` or ``ROW_AFTER_FALL``
    :param field: a field of the result of ``figuresOf`` in ``margin.js``
    """
    return element("span", labels.MISSING, data_margin_row=row, data_margin=field)


def figure_data(example: Account, number_format: Format) -> Markup:
    formatter = Formatter(number_format)

    def figure(value: Decimal) -> Dict[str, str]:
        return {"value": str(value), "text": formatter.plain(value)}

    data: Dict[str, Any] = {
        # what stands in a cell in place of a figure
        "texts": {"missing": labels.MISSING, "never": labels.NEVER, "reached": labels.REACHED},
        # the arrows in the charts, by the names of limitsOf() in margin.js: with
        # the fall of prices that leads there, or if the point is reached already
        "marks": {
            "blocked": {"ahead": labels.MARK_BLOCKED, "reached": labels.MARK_BLOCKED_REACHED},
            "sold": {"ahead": labels.MARK_SOLD, "reached": labels.MARK_SOLD_REACHED},
        },
        "format": {
            "decimalSeparator": number_format.decimal_separator,
            "groupingSeparator": number_format.grouping_separator,
        },
        # what counts as long as nothing else was entered: a figure as a
        # number and as it stands in its field
        "example": {
            "securities": figure(example.securities),
            "loan": figure(example.loan),
            "initialRate": figure(example.initial_rate),
            "maintenanceRate": figure(example.maintenance_rate),
            "currency": example.currency,
            "fall": figure(example.fall),
        },
    }

    return json_block(data, id=DATA_ID)


def styles() -> str:
    return (_FOLDER / "figure_cells.css").read_text(encoding="utf-8")


def scripts() -> list:
    """The calculation first: the script of the cells uses it."""
    calculating = _FOLDER.parent / "calculating" / "margin.js"
    return [calculating.read_text(encoding="utf-8"), (_FOLDER / "figure_cells.js").read_text(encoding="utf-8")]
