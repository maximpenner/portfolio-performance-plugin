"""The page as a whole: the conditions, the loan they are, and a chart."""

from parse import Gui
from render import Formatter, markup, notice, page, paragraph

from calculating import Conditions

from . import labels, loan_cells
from .conditions import conditions
from .curve import curve
from .loan import loan


def render_page(example: Conditions, gui: Gui) -> str:
    """
    :param example: the conditions in the fields as long as nothing else was entered
    """
    formatter = Formatter(gui.format)

    # no heading: Portfolio Performance shows the name of the plugin above the page
    body = markup(
        *(paragraph(text, muted=True) for text in labels.INTRODUCTION),
        # shown by loan_cells.js if it cannot keep what is entered
        notice(labels.NOT_KEPT, kind="warning", data_loan="not-kept", hidden=True),
        conditions(example, formatter),
        loan(),
        curve(gui.format),
        loan_cells.loan_data(example, gui.format),
    )

    return page(labels.TITLE, body, language="en", styles=[loan_cells.styles()], scripts=loan_cells.scripts())
