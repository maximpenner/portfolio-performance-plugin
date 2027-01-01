"""The page as a whole: the entries on the one side, what follows from them on the other."""

from parse import Gui
from render import Formatter, element, markup, page, paragraph

from calculating import Household

from . import cells, labels
from .entries import entries, limits
from .results import results

# the two elements that page.css puts side by side
PAGE_CLASS = "property-page"
RESULTS_CLASS = "property-results"


def render_page(example: Household, gui: Gui, currency: str) -> str:
    """
    :param example: the household in the fields as long as nothing else was entered
    :param currency: of every amount of the page: the currency of the file
    """
    formatter = Formatter(gui.format)

    # no heading: Portfolio Performance shows the name of the plugin above the page
    body = markup(
        *(paragraph(text, muted=True) for text in labels.INTRODUCTION),
        element(
            "div",
            entries(example, formatter),
            element(
                "div",
                # shown by cells.js: if it cannot keep what is entered, if nothing can be
                # calculated, and what the calculation has to say
                cells.hidden_notice(cells.NOTICE_NOT_KEPT, labels.NOT_KEPT),
                cells.hidden_notice(cells.NOTICE_NO_RESULT, labels.NO_RESULT),
                cells.hidden_notice(cells.NOTICE_NOTHING_LEFT, labels.NOTHING_LEFT),
                cells.hidden_notice(cells.NOTICE_LIMIT_BUDGET, labels.LIMIT_BUDGET, "info"),
                cells.hidden_notice(cells.NOTICE_LIMIT_INCOME, labels.LIMIT_INCOME, "info"),
                cells.hidden_notice(cells.NOTICE_LIMIT_EQUITY, labels.LIMIT_EQUITY, "info"),
                results(gui.format, currency),
                class_=RESULTS_CLASS,
            ),
            class_=PAGE_CLASS,
        ),
        cells.data(limits(), gui.format, currency),
    )

    return page(labels.TITLE, body, language="en", styles=[cells.styles()], scripts=cells.scripts())
