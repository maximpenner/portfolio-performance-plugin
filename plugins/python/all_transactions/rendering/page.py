"""The page as a whole: the timeline and the table, one tab each."""

from parse import Gui
from render import Formatter, page, paragraph, tabs

from calculating import Listing

from . import labels
from .table_tab import table_tab
from .timeline_tab import timeline_tab


def render_page(listing: Listing, gui: Gui) -> str:
    formatter = Formatter(gui.format)

    # no heading: Portfolio Performance shows the name of the plugin above the page
    if not listing.entries:
        return page(labels.TITLE, paragraph(labels.NO_TRANSACTIONS, muted=True), language="en")

    body = tabs(
        [
            (labels.TAB_TIMELINE, timeline_tab(listing, formatter, gui.locale)),
            (labels.TAB_TABLE, table_tab(listing, formatter)),
        ]
    )

    return page(labels.TITLE, body, language="en")
