"""The graphical elements of ``plugins/shared/web`` as Python functions.

Each function returns the HTML of one element. ``plugins/shared/web/README.md``
describes the elements themselves.
"""

import json
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Iterable, Mapping, Optional, Sequence, Tuple

from .markup import Markup, element, markup


def heading(text: Any, level: int = 1) -> Markup:
    return element("h%d" % level, text)


def paragraph(*content: Any, muted: bool = False) -> Markup:
    return element("p", *content, class_="pp-muted" if muted else None)


def notice(*content: Any, kind: str = "info", **attributes: Any) -> Markup:
    """
    :param kind: "info", "warning" or "error"
    :param attributes: further attributes, for example ``hidden``
    """
    return element("div", *content, class_="pp-notice pp-notice-%s" % kind, **attributes)


def tiles(values: Iterable[Tuple[Any, Any]]) -> Markup:
    """A row of boxes, each with a label and one prominent value."""
    return element(
        "div",
        *(
            element(
                "div",
                element("div", label, class_="pp-tile-label"),
                element("div", value, class_="pp-tile-value"),
                class_="pp-tile",
            )
            for label, value in values
        ),
        class_="pp-tiles",
    )


def key_values(pairs: Iterable[Tuple[Any, Any]]) -> Markup:
    return element(
        "dl",
        *(markup(element("dt", key), element("dd", value)) for key, value in pairs),
        class_="pp-key-values",
    )


@dataclass(frozen=True)
class Column:
    label: str
    # right-aligned, with digits of equal width
    numeric: bool = False


@dataclass(frozen=True)
class Cell:
    """A cell of a table that is sorted by something else than its text."""

    content: Any
    # a number, or a date: an amount or a date as it is written for the reader does not sort by its text
    sort: Any


def table(
    columns: Sequence[Column],
    rows: Iterable[Sequence[Any]],
    footer: Optional[Sequence[Any]] = None,
    sortable: bool = False,
) -> Markup:
    """
    :param rows: a cell is its content, or a :class:`Cell`
    :param footer: one more row, shown in bold, for totals
    :param sortable: a click on a heading sorts the rows by that column
    """

    def cell(tag: str, column: Column, value: Any) -> Markup:
        class_ = "pp-number" if column.numeric else None

        if isinstance(value, Cell):
            return element(tag, value.content, class_=class_, data_sort=_sort_value(value.sort))

        return element(tag, value, class_=class_)

    def cells(tag: str, values: Sequence[Any]) -> Markup:
        return markup(*(cell(tag, column, value) for column, value in zip(columns, values)))

    parts = [
        element("thead", element("tr", cells("th", [column.label for column in columns]))),
        element("tbody", *(element("tr", cells("td", row)) for row in rows)),
    ]

    if footer is not None:
        parts.append(element("tfoot", element("tr", cells("td", footer))))

    return element("table", *parts, class_="pp-table pp-sortable" if sortable else "pp-table")


def _sort_value(value: Any) -> str:
    """As ``pp-elements.js`` reads it: a number with a point, a date in ISO format."""
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return format(value, "f")
    return "" if value is None else str(value)


def panel(*content: Any, **attributes: Any) -> Markup:
    """A box around content that belongs together."""
    return element("div", *content, class_="pp-panel", **attributes)


def chip(text: Any) -> Markup:
    """A small rounded label."""
    return element("span", text, class_="pp-chip")


def text_input(value: str = "", numeric: bool = False, invalid: bool = False, **attributes: Any) -> Markup:
    """A field to type into. What happens with the text is up to a script of the plugin.

    :param numeric: right-aligned, with digits of equal width
    :param invalid: marked as text that cannot be read
    :param attributes: further attributes, for example ``placeholder`` or ``data_field``
    """
    classes = ["pp-input"]
    if numeric:
        classes.append("pp-number")
    if invalid:
        classes.append("pp-invalid")

    return element("input", type="text", value=value, class_=" ".join(classes), **attributes)


def long_text_input(
    heading: str, value: str = "", label: Optional[str] = None, close_label: Optional[str] = None, **attributes: Any
) -> Markup:
    """A field for a text that can be long: it shows the first words, and a button behind it opens a window with all.

    A script of the plugin finds both in the ``<textarea>``, which has the further attributes.

    :param heading: the heading of the window
    :param label: replaces the English text that the button shows while the pointer is on it
    :param close_label: replaces the English text of the button that closes the window
    :param attributes: as for ``text_input``
    """
    # a browser drops a line break right after the start of a <textarea>: a text that begins with one gets a second
    text = "\n" + value if value[:1] in ("\n", "\r") else value
    return element(
        "pp-long-text",
        element("textarea", text, class_="pp-input", rows=1, **attributes),
        heading=heading,
        label=label,
        close_label=close_label,
    )


def select(options: Iterable[Tuple[str, Any]], selected: Optional[str] = None, **attributes: Any) -> Markup:
    """A list to pick one entry from.

    :param options: value and label of each entry
    :param selected: value of the entry picked initially; the first one if not given
    """
    return element(
        "select",
        *(element("option", label, value=value, selected=value == selected) for value, label in options),
        class_="pp-select",
        **attributes,
    )


def slider(value: int, minimum: int, maximum: int, step: int = 1, **attributes: Any) -> Markup:
    """A knob to drag from the one end of a range to the other. It shows no figure: a script
    of the plugin writes the value next to it.

    :param step: the values it can stand at are this far apart, counted from the minimum
    """
    return element(
        "input",
        type="range",
        min=minimum,
        max=maximum,
        step=step,
        value=value,
        class_="pp-slider",
        **attributes,
    )


def fields(rows: Iterable[Tuple[str, Any, Any, Any]]) -> Markup:
    """Fields below each other, each with its name before it and a remark behind it.

    :param rows: for each field the id it was made with, its name, the field itself and the
        remark, which can be empty
    """
    return element(
        "div",
        *(
            markup(element("label", label, for_=id_), field, element("span", hint, class_="pp-field-hint"))
            for id_, label, field, hint in rows
        ),
        class_="pp-fields",
    )


def period_filter(start: Optional[date] = None, end: Optional[date] = None, **attributes: Any) -> Markup:
    """The time filter: a box with the two ends of a period, each a day and a time.

    A script of the plugin reads what is entered from the property ``period`` of
    the element, and listens for "input". Its button goes back to the period it
    starts with, which should therefore be the longest there is.

    :param start: the day it starts with, None for no limit
    :param end: the same for the other end; all of this day is included
    """
    return element(
        "pp-period",
        from_=start.isoformat() if start else None,
        to=end.isoformat() if end else None,
        **attributes,
    )


def button(text: Any, **attributes: Any) -> Markup:
    """A button. What a click does is up to a script of the plugin."""
    return element("button", text, type="button", class_="pp-button", **attributes)


def copy_text(text: str) -> Markup:
    """A short text as a button; a click copies it to the clipboard."""
    return element("button", text, type="button", class_="pp-copy", title="Click to copy")


def code(text: Any) -> Markup:
    """Text shown as it is typed: in a font of equal width, with its line breaks."""
    return element("pre", text, class_="pp-code")


def details(summary: Any, *content: Any, opened: bool = False) -> Markup:
    """Content that is shown only after a click on its summary."""
    return element("details", element("summary", summary), *content, class_="pp-details", open=opened)


def section(summary: Any, *content: Any, opened: bool = False, **attributes: Any) -> Markup:
    """A box with a line of its own at the top; a click on the line shows or hides the content.

    :param summary: the line: a name, optionally followed by chips or muted text
    """
    return element(
        "details",
        element("summary", summary),
        element("div", *content, class_="pp-section-content"),
        class_="pp-section",
        open=opened,
        **attributes,
    )


def dialog(label: str, heading: str, *content: Any, close_label: Optional[str] = None) -> Markup:
    """A button; a click on it shows the content in a window above the page.

    :param label: the text of the button
    :param heading: the heading of the window
    :param close_label: replaces the English text of the button that closes the window
    """
    return element("pp-dialog", *content, label=label, heading=heading, close_label=close_label)


def tabs(pages: Iterable[Sequence[Any]]) -> Markup:
    """
    :param pages: label and content of each tab; the first one is shown initially. A third entry is the name of
        its group: tabs that follow each other with the same one stand under it
    """
    return element(
        "pp-tabs",
        *(element("pp-tab", page[1], label=page[0], group=page[2] if len(page) > 2 else None) for page in pages),
    )


@dataclass(frozen=True)
class TimelineGroup:
    """A row of the timeline."""

    id: str
    label: str
    # a name of the palette, for example "blue", or "#rrggbb"
    color: str


@dataclass(frozen=True)
class TimelineItem:
    id: str
    # id of a TimelineGroup
    group: str
    start: datetime
    # name of the entry, for lists
    label: str
    # the date as text, for lists
    when: str
    # heading of the details
    title: str
    # label and value of each line of the details; a third entry "copy" makes the value a button that copies it
    details: Sequence[Tuple[str, ...]]


def timeline(
    groups: Sequence[TimelineGroup],
    items: Sequence[TimelineItem],
    locale: str = "en",
    labels: Optional[Mapping[str, str]] = None,
) -> Markup:
    """Entries on a zoomable time axis; overlapping entries collapse into a number.

    :param locale: language of the axis, for example "de-DE"
    :param labels: replacements for the English texts of the element, see
        ``DEFAULT_LABELS`` in ``plugins/shared/web/pp-timeline.js``
    """
    data = {
        "locale": locale,
        "groups": [{"id": g.id, "label": g.label, "color": g.color} for g in groups],
        "items": [
            {
                "id": item.id,
                "group": item.group,
                "start": item.start.isoformat(timespec="seconds"),
                "label": item.label,
                "when": item.when,
                "title": item.title,
                "details": [list(pair) for pair in item.details],
            }
            for item in items
        ],
    }

    if labels:
        data["labels"] = dict(labels)

    return element("pp-timeline", json_block(data))


@dataclass(frozen=True)
class ChartSeries:
    label: str
    # one value per category; None where there is none
    values: Sequence[Optional[Decimal]]
    # a name of the palette or "#rrggbb"; without it the chart picks the next of its own colors
    color: Optional[str] = None
    # True: its values are read off the right axis, see ``ChartAxis``
    on_right: bool = False


@dataclass(frozen=True)
class ChartAxis:
    """The axis of values on the right side of a line chart, for series of another size or unit.

    It reaches from the lowest to the highest value of its series, with some
    room below and above.
    """

    # what the values are, written along the axis; the unit follows in brackets
    label: Optional[str] = None
    # shown behind the values
    unit: Optional[str] = None
    decimals: int = 2


@dataclass(frozen=True)
class ChartMark:
    """A point of a line that an arrow with a text points at."""

    # the line and the category, both counted from 0; 1.5 is halfway between the second and the third category
    series: int
    at: float
    text: str


@dataclass(frozen=True)
class ChartPlace:
    """A place in a line chart."""

    # the category, counted from 0; 1.5 is halfway between the second and the third one
    at: float
    value: Decimal


@dataclass(frozen=True)
class ChartLine:
    """A straight line between two places of a line chart, for a distance: how long, or how far down."""

    start: ChartPlace
    end: ChartPlace
    text: str = ""
    # "end" for the head of an arrow at the end, "both" for one at each end, None for none
    arrow: Optional[str] = None
    # of dashes and fainter than the others, to guide the eye
    dashed: bool = False
    # the line of the chart whose axis the values belong to, counted from 0; both are hidden together
    series: int = 0


def chart(
    kind: str,
    categories: Sequence[Any],
    series: Sequence[ChartSeries],
    title: Optional[str] = None,
    x_label: Optional[str] = None,
    y_label: Optional[str] = None,
    unit: Optional[str] = None,
    decimals: int = 2,
    number_format: Any = None,
    stacked: bool = False,
    filled: bool = False,
    height: Optional[int] = None,
    labels: Optional[Mapping[str, str]] = None,
    marks: Sequence[ChartMark] = (),
    lines: Sequence[ChartLine] = (),
    right_axis: Optional[ChartAxis] = None,
    start_at_zero: bool = False,
) -> Markup:
    """A line, bar, pie or doughnut chart, with a table of the same figures behind a button.

    :param kind: "line", "bar", "pie" or "doughnut"
    :param categories: the texts along the axis, or the names of the slices
    :param series: the lines or groups of bars; a pie or doughnut shows the first one
    :param x_label: what the categories are, written along their axis with its unit, for
        example "Time (years)"; lines and bars only
    :param y_label: what the values are, written along their axis; the unit follows in brackets
    :param unit: shown behind the values, for example "EUR"
    :param number_format: how numbers are written: ``Document.gui.format``, or any object
        with its fields ``decimal_separator`` and ``grouping_separator``
    :param stacked: bars on top of each other instead of side by side
    :param filled: a wash of color below each line
    :param height: of the drawing, in pixels
    :param labels: replacements for the English texts of the element, see
        ``DEFAULT_LABELS`` in ``plugins/shared/web/pp-chart.js``
    :param marks: points an arrow with a text points at; lines only
    :param lines: straight lines between two places, each with a text; in a line chart only
    :param right_axis: a second axis of values, for the series that are ``on_right``; lines only
    :param start_at_zero: the axes of values start at zero, or below it for a negative value;
        bars always do
    """
    data: dict = {
        "type": kind,
        "categories": [str(category) for category in categories],
        "series": [_chart_series(entry) for entry in series],
        "decimals": decimals,
    }

    if title:
        data["title"] = title
    if x_label:
        data["xLabel"] = x_label
    if y_label:
        data["yLabel"] = y_label
    if unit:
        data["unit"] = unit
    if number_format is not None:
        data["format"] = _separators(number_format)
    if stacked:
        data["stacked"] = True
    if filled:
        data["filled"] = True
    if height:
        data["height"] = height
    if labels:
        data["labels"] = dict(labels)
    if marks:
        data["marks"] = [{"series": mark.series, "at": float(mark.at), "text": mark.text} for mark in marks]
    if lines:
        data["lines"] = [_chart_line(line) for line in lines]
    if right_axis is not None:
        data["rightAxis"] = _chart_axis(right_axis)
    if start_at_zero:
        data["startAtZero"] = True

    return element("pp-chart", json_block(data))


@dataclass(frozen=True)
class SankeyBlock:
    """One block of a Sankey diagram, as tall as its value."""

    id: str
    # counted from 0
    column: int
    label: str
    value: Decimal
    # the blocks of a column that have the same one follow each other, and it is written above them
    group: Optional[str] = None
    # a name of the palette or "#rrggbb"
    color: str = "gray"
    # blocks and bands with the same one are brought out together
    trace: Optional[str] = None
    # label and value of each line that hovering shows; without any it is the value
    details: Sequence[Tuple[str, str]] = ()


@dataclass(frozen=True)
class SankeyBand:
    """A band to the next column. Without a block at one end it fades in or out."""

    label: str
    # ids of blocks
    start_block: Optional[str] = None
    end_block: Optional[str] = None
    # how wide it is at each of them, in the unit of the values
    start: Optional[Decimal] = None
    end: Optional[Decimal] = None
    # as for a block
    color: str = "gray"
    trace: Optional[str] = None
    details: Sequence[Tuple[str, str]] = ()


def sankey(
    columns: Sequence[Any],
    blocks: Sequence[SankeyBlock],
    bands: Sequence[SankeyBand],
    title: Optional[str] = None,
    legend: Sequence[Tuple[str, str]] = (),
    unit: Optional[str] = None,
    decimals: int = 2,
    number_format: Any = None,
    height: Optional[int] = None,
    labels: Optional[Mapping[str, str]] = None,
    lanes: Sequence[str] = (),
    lines: Sequence[str] = (),
    fewest_turns: bool = False,
) -> Markup:
    """A Sankey diagram, with a table of the values of its blocks behind a button.

    :param columns: their names
    :param blocks: in the order in which they are drawn in their column
    :param legend: the name and the color of each entry
    :param unit: shown behind the values, for example "EUR"
    :param number_format: as for ``chart``
    :param height: of the drawing, in pixels; without it, it depends on the number of blocks
    :param labels: replacements for the English texts of the element, see
        ``DEFAULT_LABELS`` in ``plugins/shared/web/pp-sankey.js``
    :param lanes: the groups from the top to the bottom, if each is to keep its place in all
        columns, also where it does not need it
    :param lines: the groups in the same way, if there are to be lines between them
    :param fewest_turns: draw the groups and blocks in the order in which the bands turn least
    """
    data: dict = {
        "columns": [str(column) for column in columns],
        "blocks": [_sankey_block(block) for block in blocks],
        "bands": [_sankey_band(band) for band in bands],
        "decimals": decimals,
    }

    if title:
        data["title"] = title
    if legend:
        data["legend"] = [{"label": label, "color": color} for label, color in legend]
    if unit:
        data["unit"] = unit
    if number_format is not None:
        data["format"] = _separators(number_format)
    if height:
        data["height"] = height
    if labels:
        data["labels"] = dict(labels)
    if lanes:
        data["lanes"] = list(lanes)
    if lines:
        data["lines"] = list(lines)
    if fewest_turns:
        data["fewestTurns"] = True

    return element("pp-sankey", json_block(data))


def _sankey_block(block: SankeyBlock) -> dict:
    data = {"id": block.id, "column": block.column, "value": float(block.value), **_sankey_looks(block)}
    if block.group:
        data["group"] = block.group
    return data


def _sankey_band(band: SankeyBand) -> dict:
    data = _sankey_looks(band)
    for name, block in (("from", band.start_block), ("to", band.end_block)):
        if block is not None:
            data[name] = block
    for name, width in (("start", band.start), ("end", band.end)):
        if width is not None:
            data[name] = float(width)
    return data


def _sankey_looks(part: Any) -> dict:
    """What a block and a band have alike."""
    data = {"label": part.label, "color": part.color}
    if part.trace is not None:
        data["trace"] = part.trace
    if part.details:
        data["details"] = [list(pair) for pair in part.details]
    return data


def _separators(number_format: Any) -> dict:
    return {
        "decimalSeparator": number_format.decimal_separator,
        "groupingSeparator": number_format.grouping_separator,
    }


def _chart_series(series: ChartSeries) -> dict:
    # a drawing needs no exact figures, and JSON has no decimal numbers of its own
    entry: dict = {
        "label": series.label,
        "values": [None if value is None else float(value) for value in series.values],
    }
    if series.color:
        entry["color"] = series.color
    if series.on_right:
        entry["axis"] = "right"
    return entry


def _chart_line(line: ChartLine) -> dict:
    entry: dict = {
        "series": line.series,
        "from": {"at": float(line.start.at), "value": float(line.start.value)},
        "to": {"at": float(line.end.at), "value": float(line.end.value)},
    }
    if line.text:
        entry["text"] = line.text
    if line.arrow:
        entry["arrow"] = line.arrow
    if line.dashed:
        entry["dashed"] = True
    return entry


def _chart_axis(axis: ChartAxis) -> dict:
    entry: dict = {"decimals": axis.decimals}
    if axis.label:
        entry["label"] = axis.label
    if axis.unit:
        entry["unit"] = axis.unit
    return entry


def json_block(data: Any, **attributes: Any) -> Markup:
    """Data for a script of the page, as an element the browser does not show.

    A script reads it with ``JSON.parse(element.textContent)``.

    :param attributes: further attributes, for example ``id``
    """
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    # the block must not be able to end the script element it sits in
    text = text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return element("script", Markup(text), type="application/json", **attributes)
