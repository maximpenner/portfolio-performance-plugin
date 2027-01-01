"""The places that ``cells.js`` fills, and the data it works with.

Every figure of the page depends on what is entered in it. ``budget.js`` in
``calculating`` does the arithmetic and ``cells.js`` writes the results into
the cells, the table and the charts made here. Which figure goes where is said
here, by the names that ``budgetOf`` in ``budget.js`` gives them.
"""

from pathlib import Path
from typing import Any, Dict, Mapping, Sequence

from parse import Format
from render import Markup, element, json_block, notice

from . import labels

_FOLDER = Path(__file__).resolve().parent

# id of the element with the data
DATA_ID = "private-property-data"

# the rows of cells: the key figures, and the sums below the table of the years
ROW_FIGURES = "figures"
ROW_SUMS = "sums"

# the notices: two of the page, and those that budgetOf() names
NOTICE_NOT_KEPT = "not-kept"
NOTICE_NO_RESULT = "no-result"
NOTICE_NOTHING_LEFT = "nothing-left"
NOTICE_LARGE_SHARE = "large-share"
NOTICE_EQUITY_BELOW_COSTS = "equity-below-costs"
NOTICE_NOT_PAID_BACK = "not-paid-back"

# the charts and the table
CHART_MONTH = "month"
CHART_PURCHASE = "purchase"
CHART_LOAN = "loan"
CHART_RATES = "rates"
TABLE_YEARS = "years"

# how a figure is written, see show() in pp-fields.js
AMOUNT = {"decimals": 2, "isAmount": True}
SHARE = {"decimals": 1, "factor": 100, "unit": "%"}
RATE = {"decimals": 2, "factor": 100, "unit": "%"}
YEARS = {"decimals": 1, "unit": labels.YEARS_UNIT}

# every figure of a cell
CELLS: Mapping[str, Mapping[str, Any]] = {
    "income": AMOUNT,
    "living": AMOUNT,
    "running": AMOUNT,
    "payment": AMOUNT,
    "paymentPerYear": AMOUNT,
    "loanRate": RATE,
    "costsRate": RATE,
    "paymentShare": SHARE,
    "loan": AMOUNT,
    "equity": AMOUNT,
    "budget": AMOUNT,
    "price": AMOUNT,
    "purchaseCosts": AMOUNT,
    "transferTax": AMOUNT,
    "notary": AMOUNT,
    "agent": AMOUNT,
    "equityShare": SHARE,
    "loanShare": SHARE,
    "firstInterest": AMOUNT,
    "firstRepayment": AMOUNT,
    "remainingDebt": AMOUNT,
    "remainingShare": SHARE,
    "interestWhileFixed": AMOUNT,
    "paidBackAfter": YEARS,
    "interestOfAllYears": AMOUNT,
    # only sums
    "interest": AMOUNT,
    "repayment": AMOUNT,
}

# the columns of the table of the years: the name of the figure of a year, and how it is written; the year is a text
_PLAIN = {"decimals": 2}
YEAR_COLUMNS: Sequence[Mapping[str, Any]] = (
    {"name": "year"},
    {"name": "rate", "figure": RATE},
    {"name": "debt", "figure": _PLAIN},
    {"name": "interest", "figure": _PLAIN},
    {"name": "repayment", "figure": _PLAIN},
    {"name": "remaining", "figure": _PLAIN},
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
    :param limits: by the name of each field what may stand in it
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
    calculating = _FOLDER.parent / "calculating" / "budget.js"
    return [calculating.read_text(encoding="utf-8"), (_FOLDER / "cells.js").read_text(encoding="utf-8")]
