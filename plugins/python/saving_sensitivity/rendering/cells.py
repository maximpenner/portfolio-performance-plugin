"""The places that ``cells.js`` fills, and the data it works with.

Every figure of the page depends on what is entered in it. ``savings.js`` in
``calculating`` does the arithmetic and ``cells.js`` writes the results into
the cells, the table and the charts made here. Which figure goes where is said
here, by the names that ``planOf`` in ``savings.js`` gives them.
"""

from pathlib import Path
from typing import Any, Dict, Mapping, Sequence

from parse import Format
from render import Markup, element, json_block, notice

from . import labels

_FOLDER = Path(__file__).resolve().parent

# id of the element with the data
DATA_ID = "saving-sensitivity-data"

# the rows of cells: the key figures, and the sums below the table of the years
ROW_FIGURES = "figures"
ROW_SUMS = "sums"

# the notices
NOTICE_NOT_KEPT = "not-kept"
NOTICE_NO_RESULT = "no-result"

# the charts and the table
CHART_GROWTH = "growth"
CHART_SAVING = "saving"
CHART_INTEREST = "interest"
CHART_INITIAL = "initial"
CHART_YEARS = "years"
CHART_INCREASE = "increase"
CHART_TIMING = "timing"
CHART_CREDITING = "crediting"
TABLE_YEARS = "years"

# how a figure is written, see show() in pp-fields.js
AMOUNT = {"decimals": 2, "isAmount": True}
SHARE = {"decimals": 1, "factor": 100, "unit": "%"}
RATE = {"decimals": 3, "factor": 100, "unit": "%"}
COUNT = {"decimals": 0}

# every figure of a cell
CELLS: Mapping[str, Mapping[str, Any]] = {
    "initial": AMOUNT,
    "payments": COUNT,
    "lastSaving": AMOUNT,
    "savings": AMOUNT,
    "paidIn": AMOUNT,
    "interest": AMOUNT,
    "finalSum": AMOUNT,
    "interestShare": SHARE,
    "interestPerPeriod": RATE,
    "effectiveRate": RATE,
}

# the columns of the table of the years: the name of the figure of a year, and how it is written; the year is a text
_PLAIN = {"decimals": 2}
YEAR_COLUMNS: Sequence[Mapping[str, Any]] = (
    {"name": "year"},
    {"name": "saving", "figure": _PLAIN},
    {"name": "savings", "figure": _PLAIN},
    {"name": "interest", "figure": _PLAIN},
    {"name": "sum", "figure": _PLAIN},
)


def cell(row: str, figure: str) -> Markup:
    """A place for one figure.

    :param row: ``ROW_FIGURES`` or ``ROW_SUMS``
    :param figure: a name of ``CELLS``
    """
    return element("span", labels.MISSING, data_saving_row=row, data_saving=figure)


def hidden_notice(name: str, text: str) -> Markup:
    """A notice that ``cells.js`` shows when it applies."""
    return notice(text, kind="warning", data_saving_notice=name, hidden=True)


def data(limits: Mapping[str, Mapping[str, Any]], number_format: Format, currency: str) -> Markup:
    """
    :param limits: by the name of each field for a figure what may stand in it
    :param currency: of every amount of the page
    """
    content: Dict[str, Any] = {
        "missing": labels.MISSING,
        "format": {
            "decimalSeparator": number_format.decimal_separator,
            "groupingSeparator": number_format.grouping_separator,
        },
        "currency": currency,
        "fields": limits,
        "cells": CELLS,
        "tables": {TABLE_YEARS: YEAR_COLUMNS},
        "mark": labels.MARK,
    }

    return json_block(content, id=DATA_ID)


def styles() -> str:
    return (_FOLDER / "page.css").read_text(encoding="utf-8")


def scripts() -> list:
    """The calculation first: the script of the cells uses it."""
    calculating = _FOLDER.parent / "calculating" / "savings.js"
    return [calculating.read_text(encoding="utf-8"), (_FOLDER / "cells.js").read_text(encoding="utf-8")]
