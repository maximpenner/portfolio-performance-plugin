"""The cells that ``loan_cells.js`` fills, and the data it works with.

Every figure of the page depends on what is entered in it. ``loan.js`` in
``calculating`` does the arithmetic and ``loan_cells.js`` writes the results
into the cells made here.
"""

from decimal import Decimal
from pathlib import Path
from typing import Any, Dict

from parse import Format
from render import Formatter, Markup, element, json_block

from calculating import Conditions

from . import labels

_FOLDER = Path(__file__).resolve().parent

# id of the element with the data
DATA_ID = "box-spread-loan-data"

# the rows of figures: the loan at the fill price entered, and one price step below and above it
ROW_STEP_DOWN = "step-down"
ROW_AS_ENTERED = "as-entered"
ROW_STEP_UP = "step-up"


def loan_cell(row: str, field: str) -> Markup:
    """A place for one figure of a row.

    :param row: ``ROW_STEP_DOWN``, ``ROW_AS_ENTERED`` or ``ROW_STEP_UP``
    :param field: a field of the result of ``loanOf`` in ``loan.js``
    """
    return element("span", labels.MISSING, data_loan_row=row, data_loan=field)


def loan_data(example: Conditions, number_format: Format) -> Markup:
    formatter = Formatter(number_format)

    def figure(value: Decimal) -> Dict[str, str]:
        return {"value": str(value), "text": formatter.plain(value)}

    data: Dict[str, Any] = {
        "missing": labels.MISSING,
        "format": {
            "decimalSeparator": number_format.decimal_separator,
            "groupingSeparator": number_format.grouping_separator,
        },
        # what counts as long as nothing else was entered. A figure as a
        # number and as it stands in its field, a day as year-month-day
        "example": {
            "upperStrike": figure(example.upper_strike),
            "lowerStrike": figure(example.lower_strike),
            "multiplier": figure(example.multiplier),
            "fees": figure(example.fees),
            "currency": example.currency,
            "fillPrice": figure(example.fill_price),
            "priceStep": figure(example.price_step),
            "start": example.start.isoformat(),
            "expiry": example.expiry.isoformat(),
        },
    }

    return json_block(data, id=DATA_ID)


def styles() -> str:
    return (_FOLDER / "loan_cells.css").read_text(encoding="utf-8")


def scripts() -> list:
    """The calculation first: the script of the cells uses it."""
    calculating = _FOLDER.parent / "calculating" / "loan.js"
    return [calculating.read_text(encoding="utf-8"), (_FOLDER / "loan_cells.js").read_text(encoding="utf-8")]
