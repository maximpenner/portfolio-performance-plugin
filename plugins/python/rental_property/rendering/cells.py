"""The places that ``cells.js`` fills, and the data it works with.

Every figure of the page depends on what is entered in it. ``plan.js`` in
``calculating`` does the arithmetic and ``cells.js`` writes the results into
the cells, the table and the charts made here. Which figure goes where is said
here, by the names that ``planOf`` in ``plan.js`` gives them.
"""

from pathlib import Path
from typing import Any, Dict, Mapping, Sequence

from parse import Format
from render import Markup, element, json_block, notice

from . import labels

_FOLDER = Path(__file__).resolve().parent

# id of the element with the data
DATA_ID = "rental-property-data"

# the rows of cells: the key figures, and the sums below the table of the years
ROW_FIGURES = "figures"
ROW_SUMS = "sums"

# the notices: two of the page, and those that planOf() names
NOTICE_NOT_KEPT = "not-kept"
NOTICE_NO_RESULT = "no-result"
NOTICE_EQUITY_ABOVE_COST = "equity-above-cost"
NOTICE_SALE_TAXED = "sale-taxed"

# the charts and the table
CHART_VALUE = "value"
CHART_LOAN = "loan"
CHART_FLOWS = "flows"
CHART_CASH_FLOW = "cashFlow"
TABLE_YEARS = "years"

# how a figure is written, see show() in pp-fields.js
AMOUNT = {"decimals": 2, "isAmount": True}
GAIN = {"decimals": 2, "isAmount": True, "withPlus": True, "isColored": True}
SHARE = {"decimals": 1, "factor": 100, "unit": "%"}
YIELD = {"decimals": 2, "factor": 100, "unit": "%"}
RETURN = {"decimals": 2, "factor": 100, "unit": "%", "withPlus": True, "isColored": True}
FACTOR = {"decimals": 1}

# every figure of a cell; one of a sum is written like the key figure of the same name
CELLS: Mapping[str, Mapping[str, Any]] = {
    "price": AMOUNT,
    "purchaseCosts": AMOUNT,
    "totalCost": AMOUNT,
    "equity": AMOUNT,
    "equityShare": SHARE,
    "loan": AMOUNT,
    "loanShare": SHARE,
    "paymentPerMonth": AMOUNT,
    "paymentPerYear": AMOUNT,
    "rent": AMOUNT,
    "upkeep": AMOUNT,
    "depreciation": AMOUNT,
    "grossYield": YIELD,
    "netYield": YIELD,
    "priceToRent": FACTOR,
    "cashFlowPerMonth": GAIN,
    "salePrice": AMOUNT,
    "valueRise": SHARE,
    "remainingDebt": AMOUNT,
    "remainingShare": SHARE,
    "saleTax": AMOUNT,
    "payout": AMOUNT,
    "cashFlows": GAIN,
    "gain": GAIN,
    "gainPerYear": GAIN,
    "gainPerMonth": GAIN,
    "returnOnEquity": RETURN,
    # only sums
    "interest": AMOUNT,
    "repayment": AMOUNT,
    "taxable": AMOUNT,
    "tax": AMOUNT,
    "cashFlow": GAIN,
}

# the columns of the table of the years: the name of the figure of a year, and how it is written; the year is a text
_PLAIN = {"decimals": 2}
_SIGNED = {"decimals": 2, "withPlus": True, "isColored": True}
YEAR_COLUMNS: Sequence[Mapping[str, Any]] = (
    {"name": "year"},
    {"name": "value", "figure": _PLAIN},
    {"name": "debt", "figure": _PLAIN},
    {"name": "rent", "figure": _PLAIN},
    {"name": "upkeep", "figure": _PLAIN},
    {"name": "interest", "figure": _PLAIN},
    {"name": "repayment", "figure": _PLAIN},
    {"name": "taxable", "figure": _PLAIN},
    {"name": "tax", "figure": _PLAIN},
    {"name": "cashFlow", "figure": _SIGNED},
)


def cell(row: str, figure: str) -> Markup:
    """A place for one figure.

    :param row: ``ROW_FIGURES`` or ``ROW_SUMS``
    :param figure: a name of ``CELLS``
    """
    return element("span", labels.MISSING, data_property_row=row, data_property=figure)


def hidden_notice(name: str, text: str) -> Markup:
    """A warning that ``cells.js`` shows when it applies."""
    return notice(text, kind="warning", data_property_notice=name, hidden=True)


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
    }

    return json_block(content, id=DATA_ID)


def styles() -> str:
    return (_FOLDER / "page.css").read_text(encoding="utf-8")


def scripts() -> list:
    """The calculation first: the script of the cells uses it."""
    calculating = _FOLDER.parent / "calculating" / "plan.js"
    return [calculating.read_text(encoding="utf-8"), (_FOLDER / "cells.js").read_text(encoding="utf-8")]
