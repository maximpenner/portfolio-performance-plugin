"""The page as a whole: the choices, the figures above the tabs, the tabs, and what the script of the page needs."""

from pathlib import Path
from typing import Any, List

from parse import Gui
from render import (
    ChartSeries,
    Column,
    Formatter,
    Markup,
    chart,
    element,
    fields,
    json_block,
    markup,
    notice,
    page,
    paragraph,
    period_filter,
    select,
    table,
    tabs,
    tiles,
    transaction_cells,
)

from calculating import Results

from . import labels

_PLUGIN = Path(__file__).resolve().parents[1]

# id of the element with the data
DATA_ID = "transaction-statistics-data"

# the last one uses the other
SCRIPTS = ("calculating/statistics.js", "rendering/page.js")

# of the table of the largest bookings
MOST_LARGEST = 25
# bars of the tab "Over Time": a date with a mistyped year makes thousands of months
MOST_PERIODS = 1200
# of the bars over time, in pixels: next to a very large booking the usual ones are still seen
_HEIGHT = 420
# a file that covers more years starts with one bar per year
_YEARS_BY_MONTH = 3


def render_page(results: Results, gui: Gui) -> str:
    # no heading: Portfolio Performance shows the name of the plugin above the page
    return page(
        labels.TITLE,
        markup(*_content(results, gui)),
        language="en",
        styles=[(_PLUGIN / "rendering" / "page.css").read_text(encoding="utf-8")],
        scripts=[(_PLUGIN / name).read_text(encoding="utf-8") for name in SCRIPTS] if results.flows else [],
    )


def _content(results: Results, gui: Gui) -> List[Any]:
    notices = []
    if results.not_counted:
        notices.append(notice(labels.NOT_COUNTED % ", ".join(results.not_counted), kind="warning"))

    if not results.flows:
        return [*notices, paragraph(labels.NO_TRANSACTIONS, muted=True)]

    return [
        period_filter(results.flows[0].transaction.date, results.flows[-1].transaction.date),
        *notices,
        _choices(results),
        _part("remark", "p", class_="pp-muted"),
        # shown by page.js in place of the figures
        notice(kind="warning", data_statistics="nothing", hidden=True),
        _part(
            "figures",
            "div",
            tiles(
                (label, _part(name))
                for label, name in (
                    (labels.COUNT, "count"),
                    (labels.TOTAL, "total"),
                    (labels.MEDIAN, "median"),
                    (labels.AVERAGE, "average"),
                    (labels.LARGEST, "largest"),
                )
            ),
            _tabs(results, gui),
        ),
        _data(results, gui),
    ]


def _part(name: str, tag: str = "span", *content: Any, **attributes: Any) -> Markup:
    """An element that page.js finds by its name."""
    return element(tag, *content, data_statistics=name, **attributes)


def _choices(results: Results) -> Markup:
    views = [(str(place), view[0]) for place, view in enumerate(labels.VIEWS)]
    accounts = [("", labels.ALL_ACCOUNTS), *((str(place), name) for place, name in enumerate(results.accounts))]

    # an empty page would be a poor start: the first choice there is something to see of
    groups = {flow.group for flow in results.flows}
    first = next(place for place, view in enumerate(labels.VIEWS) if groups.intersection(view[1]))

    return fields(
        [
            ("statistics-view", labels.SHOWN, select(views, str(first), id="statistics-view"), ""),
            ("statistics-account", labels.ACCOUNT, select(accounts, id="statistics-account"), ""),
        ]
    )


def _tabs(results: Results, gui: Gui) -> Markup:
    def bars(name: str, title: str, x_label: str, y_label: str = labels.BOOKINGS, **others: Any) -> Markup:
        """Filled by page.js."""
        drawn = chart(
            "bar", [], [ChartSeries(y_label, [])], title=title, x_label=x_label, y_label=y_label, decimals=0,
            number_format=gui.format, **others
        )
        return _part(name, "div", drawn)

    years = results.flows[-1].transaction.date.year - results.flows[0].transaction.date.year
    length = "year" if years > _YEARS_BY_MONTH else "month"
    lengths = select(labels.LENGTHS, length, id="statistics-length")
    measures = select(labels.MEASURES, id="statistics-measure")

    over_time = [
        fields([("statistics-length", labels.LENGTH, lengths, "")]),
        notice(labels.CUT % MOST_PERIODS, kind="warning", data_statistics="cut", hidden=True),
        _part(
            "time",
            "div",
            chart(
                "bar",
                [],
                [ChartSeries(labels.IN, [], color="blue"), ChartSeries(labels.OUT, [], color="orange")],
                title=labels.PER_PERIOD,
                x_label=labels.TIME,
                y_label=labels.AMOUNT,
                unit=results.currency,
                number_format=gui.format,
                stacked=True,
                height=_HEIGHT,
            ),
        ),
        _part(
            "running",
            "div",
            chart(
                "line",
                [],
                [ChartSeries(labels.TOTAL, [])],
                title=labels.RUNNING_TOTAL,
                x_label=labels.TIME,
                y_label=labels.AMOUNT,
                unit=results.currency,
                number_format=gui.format,
            ),
        ),
    ]
    sizes = [
        bars("sizes", labels.SIZES, "%s (%s)" % (labels.AMOUNT, results.currency)),
        paragraph(labels.SIZES_REMARK, muted=True),
    ]
    rhythm = [
        fields([("statistics-measure", labels.MEASURE, measures, "")]),
        bars("months", labels.BY_MONTH, labels.BY_MONTH, height=220),
        bars("days", labels.BY_DAY, labels.BY_DAY, height=220),
        bars("weekdays", labels.BY_WEEKDAY, labels.BY_WEEKDAY, height=220),
        bars("pauses", labels.PAUSES, labels.DAYS, height=220),
        paragraph(labels.PAUSES_REMARK, muted=True),
    ]
    numbers = [Column(month, numeric=True) for month in (*labels.MONTHS, labels.TOTAL)]
    calendar = [
        paragraph(labels.CALENDAR_REMARK, muted=True),
        _part("calendar", "div", table([Column(labels.YEAR), *numbers], []), class_="transaction-statistics-calendar"),
    ]
    largest = [
        paragraph(labels.LARGEST_REMARK % MOST_LARGEST, muted=True),
        _part(
            "bookings",
            "div",
            table(
                [
                    Column(labels.DATE),
                    Column(labels.TYPE),
                    Column(labels.SECURITY),
                    Column(labels.ACCOUNT),
                    Column(labels.AMOUNT, numeric=True),
                    Column(labels.REFERENCE),
                ],
                [],
            ),
        ),
    ]

    return tabs(
        [
            (labels.TAB_TIME, markup(*over_time)),
            (labels.TAB_HISTOGRAM, markup(*sizes)),
            (labels.TAB_LARGEST, markup(*largest)),
            (labels.TAB_RHYTHM, markup(*rhythm)),
            (labels.TAB_CALENDAR, markup(*calendar)),
        ]
    )


def _data(results: Results, gui: Gui) -> Markup:
    formatter = Formatter(gui.format)

    return json_block(
        {
            "bookings": [
                {
                    "at": flow.transaction.date_time.isoformat(timespec="minutes")[:16],
                    "group": flow.group.value,
                    "account": flow.account,
                    "amount": float(flow.amount),
                    "day": formatter.date(flow.transaction.date),
                    "type": transaction_cells.KIND_LABELS[flow.transaction.kind],
                    "security": flow.transaction.security.name if flow.transaction.security else "",
                    "code": flow.code,
                }
                for flow in results.flows
            ],
            "views": [{"groups": [group.value for group in view[1]], "remark": view[2]} for view in labels.VIEWS],
            "accounts": results.accounts,
            "mostLargest": MOST_LARGEST,
            "mostPeriods": MOST_PERIODS,
            "currency": results.currency,
            "format": {
                "decimalSeparator": gui.format.decimal_separator,
                "groupingSeparator": gui.format.grouping_separator,
            },
            "texts": {
                **labels.TEXTS,
                "months": labels.MONTHS,
                "weekdays": labels.WEEKDAYS,
                "measures": {"count": labels.BOOKINGS, "amount": labels.AMOUNT},
            },
        },
        id=DATA_ID,
    )
