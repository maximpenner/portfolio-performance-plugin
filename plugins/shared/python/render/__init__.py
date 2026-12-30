"""Shared by all Python plugins: results as an HTML page.

The page is built from the graphical elements in ``plugins/shared/web``.
Nothing here calculates; values arrive finished and are only formatted and
laid out.
"""

from . import transaction_cells
from .elements import (
    Cell,
    ChartAxis,
    ChartLine,
    ChartMark,
    ChartPlace,
    ChartSeries,
    Column,
    TimelineGroup,
    TimelineItem,
    button,
    chart,
    chip,
    code,
    copy_text,
    details,
    dialog,
    fields,
    heading,
    json_block,
    key_values,
    notice,
    panel,
    paragraph,
    period_filter,
    section,
    select,
    slider,
    table,
    tabs,
    text_input,
    tiles,
    timeline,
)
from .formatting import Formatter
from .markup import Markup, element, escape, markup
from .net_worth_notices import net_worth_notices
from .page import page

__all__ = [
    "Cell",
    "ChartAxis",
    "ChartLine",
    "ChartMark",
    "ChartPlace",
    "ChartSeries",
    "Column",
    "TimelineGroup",
    "TimelineItem",
    "button",
    "chart",
    "chip",
    "code",
    "copy_text",
    "details",
    "dialog",
    "fields",
    "heading",
    "json_block",
    "key_values",
    "notice",
    "panel",
    "paragraph",
    "period_filter",
    "section",
    "select",
    "slider",
    "table",
    "tabs",
    "text_input",
    "tiles",
    "timeline",
    "Formatter",
    "Markup",
    "element",
    "escape",
    "markup",
    "net_worth_notices",
    "page",
    "transaction_cells",
]
