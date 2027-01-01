"""The page as a whole: one tab per element."""

from parse import Gui
from render import Formatter, markup, page, paragraph, tabs

from .chart_tab import chart_tab
from .dialog_tab import dialog_tab
from .input_tab import input_tab
from .key_values_tab import key_values_tab
from .notices_tab import notices_tab
from .panel_tab import panel_tab
from .sankey_tab import sankey_tab
from .table_tab import table_tab
from .tabs_tab import tabs_tab
from .text_tab import text_tab
from .tiles_tab import tiles_tab
from .timeline_tab import timeline_tab

TITLE = "Elements"
INTRODUCTION = (
    "All graphical elements of plugins/shared/web with made-up data. The HTML of each element is shown below it. "
    "A plugin in any language can use an element by writing this HTML. Current theme: %s."
)


def render_page(gui: Gui) -> str:
    formatter = Formatter(gui.format)

    body = markup(
        paragraph(INTRODUCTION % gui.theme, muted=True),
        tabs(
            [
                ("Text", text_tab(formatter)),
                ("Tiles", tiles_tab(formatter)),
                ("Key and values", key_values_tab(formatter)),
                ("Notices", notices_tab()),
                ("Panel and button", panel_tab()),
                ("Input, select and slider", input_tab(formatter)),
                ("Table", table_tab(formatter)),
                ("Tabs", tabs_tab()),
                ("Dialog", dialog_tab(formatter)),
                ("Timeline", timeline_tab(formatter, gui.locale)),
                ("Charts", chart_tab(gui.format)),
                ("Sankey diagram", sankey_tab(gui.format)),
            ]
        ),
    )

    return page(TITLE, body)
