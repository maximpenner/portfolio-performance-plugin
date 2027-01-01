"""The page as a whole: the overview, the missing prices, the prices per year and the long gaps, one tab each."""

from pathlib import Path

from parse import Gui
from render import Formatter, page, paragraph, tabs

from calculating import Results

from . import labels
from .gaps_tab import gaps_tab
from .missing_tab import missing_tab
from .overview_tab import overview_tab
from .years_tab import years_tab

# how the names of the columns of the overview and the sentences of the missing prices take several lines
_STYLES = Path(__file__).resolve().parent / "page.css"


def render_page(results: Results, gui: Gui) -> str:
    formatter = Formatter(gui.format)

    # no heading: Portfolio Performance shows the name of the plugin above the page
    if not results.securities:
        return page(labels.TITLE, paragraph(labels.NO_SECURITIES, muted=True), language="en")

    body = tabs(
        [
            (labels.TAB_OVERVIEW, overview_tab(results, formatter)),
            (labels.TAB_MISSING, missing_tab(results, formatter)),
            (labels.TAB_YEARS, years_tab(results, formatter)),
            (labels.TAB_GAPS, gaps_tab(results, formatter)),
        ]
    )

    return page(labels.TITLE, body, language="en", styles=[_STYLES.read_text(encoding="utf-8")])
