"""The page as a whole: how many differences there are, and a list of each kind."""

from typing import Optional

from parse import Gui
from render import Formatter, heading, markup, notice, page, paragraph, tiles

from calculating import Changes
from parsing import Opening

from . import labels
from .tables import changes_table, transactions_table


def render_page(changes: Optional[Changes], opening: Optional[Opening], gui: Gui) -> str:
    """:param changes: None, like the opening, if there is nothing to compare with"""
    formatter = Formatter(gui.format)

    # no heading: Portfolio Performance shows the name of the plugin above the page
    if changes is None or opening is None:
        return page(labels.TITLE, notice(labels.NOT_KEPT, kind="warning"), language="en")

    lists = (
        (labels.NEW, changes.added, transactions_table),
        (labels.DELETED, changes.deleted, transactions_table),
        (labels.CHANGED, changes.changed, changes_table),
    )

    body = markup(
        paragraph(labels.INTRODUCTION % formatter.date_time(opening.opened_at), muted=True),
        paragraph(labels.STARTS_OVER, muted=True),
        tiles([(label, len(entries)) for label, entries, _ in lists]),
        notice(labels.NOTHING_CHANGED) if changes.is_empty else "",
        *(
            markup(heading(label, 2), table(entries, formatter))
            for label, entries, table in lists
            if entries
        ),
    )

    return page(labels.TITLE, body, language="en")
