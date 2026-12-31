"""The page as a whole: the account, its key figures, and three charts."""

from parse import Gui
from render import Formatter, markup, notice, page, paragraph

from calculating import Account

from . import figure_cells, labels
from .account import account
from .charts import liquidity_charts, parts_chart
from .figures import all_figures, key_figures


def render_page(example: Account, gui: Gui) -> str:
    """
    :param example: the account in the fields as long as nothing else was entered
    """
    formatter = Formatter(gui.format)

    # no heading: Portfolio Performance shows the name of the plugin above the page
    body = markup(
        *(paragraph(text, muted=True) for text in labels.INTRODUCTION),
        # shown by figure_cells.js if it cannot keep what is entered
        notice(labels.NOT_KEPT, kind="warning", data_margin_notice=figure_cells.NOTICE_NOT_KEPT, hidden=True),
        account(example, formatter),
        key_figures(),
        parts_chart(gui.format),
        all_figures(),
        liquidity_charts(gui.format),
        figure_cells.figure_data(example, gui.format),
    )

    return page(labels.TITLE, body, language="en", styles=[figure_cells.styles()], scripts=figure_cells.scripts())
