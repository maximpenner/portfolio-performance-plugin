"""The page as a whole: the time filter, the chart, what was found, and what the script of the page needs."""

from pathlib import Path
from typing import Any, List

from parse import Format, Gui
from render import (
    ChartSeries,
    Formatter,
    Markup,
    chart,
    element,
    json_block,
    key_values,
    markup,
    net_worth_notices,
    notice,
    page,
    paragraph,
    period_filter,
)

from calculating import Results

from . import labels

_PLUGIN = Path(__file__).resolve().parents[1]
_HEIGHT = 460

# id of the element with the data
DATA_ID = "progression-data"

# the last one uses the others
SCRIPTS = ("calculating/extremes.js", "calculating/exponential.js", "rendering/page.js")


def render_page(results: Results, gui: Gui) -> str:
    # no heading: Portfolio Performance shows the name of the plugin above the page
    return page(
        labels.TITLE,
        markup(*_content(results, gui.format)),
        language="en",
        # without a transaction there is no period
        scripts=[(_PLUGIN / name).read_text(encoding="utf-8") for name in SCRIPTS] if results.days else [],
    )


def _content(results: Results, number_format: Format) -> List[Any]:
    notices = net_worth_notices(results.days, results.left_out_since, results.net_worth.not_counted)
    if not results.days:
        return notices

    return [
        period_filter(results.days[0], results.days[-1]),
        *notices,
        # shown by page.js in place of the figures
        notice(kind="warning", data_progression="nothing", hidden=True),
        element("div", _chart(results, number_format), _found(), data_progression="figures"),
        *(paragraph(text, muted=True) for text in labels.EXPLANATION),
        _data(results, number_format),
    ]


def _chart(results: Results, number_format: Format) -> Markup:
    """With all days; ``page.js`` hands it the period that is shown, and what to mark in it."""
    formatter = Formatter(number_format)

    return chart(
        "line",
        [formatter.date(day) for day in results.days],
        [ChartSeries(labels.NET_WORTH, results.net_worth.values)],
        x_label=labels.DAY,
        y_label=labels.NET_WORTH,
        unit=results.currency,
        number_format=number_format,
        height=_HEIGHT,
    )


def _found() -> Markup:
    """What is marked in the chart, with its days and amounts. Filled by ``page.js``."""
    return key_values(
        (label, element("span", data_progression=name))
        for name, label in (
            ("highest", labels.HIGHEST),
            ("lowest", labels.LOWEST),
            ("drawdown", labels.DRAWDOWN),
            ("recovery", labels.RECOVERY),
            ("curve", labels.CURVE),
        )
    )


def _data(results: Results, number_format: Format) -> Markup:
    return json_block(
        {
            "firstDay": results.days[0].isoformat(),
            "booked": results.booked,
            "currency": results.currency,
            "format": {
                "decimalSeparator": number_format.decimal_separator,
                "groupingSeparator": number_format.grouping_separator,
            },
            "texts": {
                "title": labels.CHART_TITLE,
                "backwards": labels.BACKWARDS,
                "noDay": labels.NO_DAY,
                "inChart": labels.IN_CHART,
                "below": labels.BELOW,
                "oneDay": labels.ONE_DAY,
                "days": labels.DAYS,
            },
        },
        id=DATA_ID,
    )
