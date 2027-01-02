"""The page as a whole: the choices, the diagram, and the shares that no column of it has."""

from pathlib import Path
from typing import Any, List

from parse import Gui
from render import (
    Cell,
    Column,
    Formatter,
    Markup,
    element,
    fields,
    heading,
    json_block,
    markup,
    notice,
    page,
    paragraph,
    sankey,
    select,
    table,
)

from calculating import MOST_YEARS, Results

from . import labels

_PLUGIN = Path(__file__).resolve().parents[1]

# id of the element with the data
DATA_ID = "sankey-data"

# the last one uses the other
SCRIPTS = ("calculating/diagram.js", "rendering/page.js")


def render_page(results: Results, gui: Gui) -> str:
    formatter = Formatter(gui.format)

    # no heading: Portfolio Performance shows the name of the plugin above the page
    return page(
        labels.TITLE,
        markup(*_content(results, gui, formatter)),
        language="en",
        scripts=[(_PLUGIN / name).read_text(encoding="utf-8") for name in SCRIPTS] if results.days else [],
    )


def _content(results: Results, gui: Gui, formatter: Formatter) -> List[Any]:
    notices = _notices(results)
    if not results.days:
        return [*notices, paragraph(labels.NO_HOLDINGS, muted=True)]

    return [
        *notices,
        _choices(),
        # drawn by page.js
        sankey(
            [*(formatter.date(day) for day in results.days[:-1]), labels.TODAY],
            [],
            [],
            unit=results.currency,
            decimals=0,
            number_format=gui.format,
            labels=labels.DIAGRAM_LABELS,
        ),
        *(paragraph(text, muted=True) for text in labels.EXPLANATION),
        heading(labels.PASSED, level=2),
        *_passed(results, formatter),
        _data(results, gui, formatter),
    ]


def _notices(results: Results) -> List[Markup]:
    notices = []
    if results.left_out_since is not None:
        notices.append(notice(labels.LEFT_OUT % (results.left_out_since, MOST_YEARS), kind="warning"))
    if results.not_counted:
        notices.append(notice(labels.NOT_COUNTED % ", ".join(results.not_counted), kind="warning"))
    if results.short:
        notices.append(notice(labels.SHORT % ", ".join(results.short), kind="warning"))
    return notices


def _choices() -> Markup:
    limits = [(str(limit), "%d %%" % limit if limit else labels.NO_LIMIT) for limit in labels.LIMITS]

    choices = [
        (id_, label, select(options, selected, id=id_), hint)
        for id_, label, options, selected, hint in (
            ("sankey-measure", labels.MEASURE, labels.MEASURES, None, labels.MEASURE_HINT),
            ("sankey-colors", labels.COLORS, labels.COLOR_CHOICES, None, labels.COLORS_HINT),
            ("sankey-limit", labels.LIMIT, limits, str(labels.STANDARD_LIMIT), labels.LIMIT_HINT),
        )
    ]
    checks = [
        (id_, label, element("input", type="checkbox", id=id_), hint)
        for id_, label, hint in (
            ("sankey-keep", labels.KEEP_ROOM, labels.KEEP_ROOM_HINT),
            ("sankey-lines", labels.LINES, labels.LINES_HINT),
            ("sankey-turns", labels.FEWEST_TURNS, labels.FEWEST_TURNS_HINT),
        )
    ]
    return fields([*choices, *checks])


def _passed(results: Results, formatter: Formatter) -> List[Markup]:
    if not results.passed:
        return [paragraph(labels.PASSED_NONE, muted=True)]

    columns = [
        Column(labels.PERIOD),
        Column(labels.SECURITY),
        Column(labels.ACCOUNT),
        Column(labels.SHARES, numeric=True),
        Column(labels.PAID, numeric=True),
        Column(labels.RECEIVED, numeric=True),
        Column(labels.RESULT, numeric=True),
    ]

    def amount(value: Any) -> Cell:
        return Cell(formatter.amount(value, results.currency), value)

    rows = [
        (
            str(results.days[entry.day].year),
            results.securities[entry.security],
            results.accounts[entry.account],
            Cell(formatter.shares(entry.shares), entry.shares),
            amount(entry.paid),
            amount(entry.received),
            amount(entry.received - entry.paid),
        )
        for entry in results.passed
    ]
    return [paragraph(labels.PASSED_INTRODUCTION, muted=True), table(columns, rows, sortable=True)]


def _data(results: Results, gui: Gui, formatter: Formatter) -> Markup:
    def figure(value: Any) -> Any:
        return None if value is None else float(value)

    return json_block(
        {
            "days": [formatter.date(day) for day in results.days],
            "accounts": results.accounts,
            "securities": results.securities,
            "holdings": [
                {
                    "day": entry.day,
                    "account": entry.account,
                    "security": entry.security,
                    "shares": figure(entry.shares),
                    "price": figure(entry.price),
                    "value": figure(entry.value),
                    "paid": figure(entry.paid),
                }
                for entry in results.holdings
            ],
            "flows": [
                {
                    "day": entry.day,
                    "security": entry.security,
                    "source": entry.source,
                    "target": entry.target,
                    "shares": figure(entry.shares),
                    "valueBefore": figure(entry.value_before),
                    "valueAfter": figure(entry.value_after),
                    "paid": figure(entry.paid),
                    "received": figure(entry.received),
                    "hasDeliveries": entry.has_deliveries,
                }
                for entry in results.flows
            ],
            "currency": results.currency,
            "format": {
                "decimalSeparator": gui.format.decimal_separator,
                "groupingSeparator": gui.format.grouping_separator,
            },
            "texts": labels.TEXTS,
        },
        id=DATA_ID,
    )
