"""The page as a whole: its tabs, the windows above it, and what its scripts need."""

from pathlib import Path
from typing import Any, Tuple

from parse import FileInfo, Gui
from render import Formatter, Markup, json_block, markup, notice, page, tabs

from calculating import Results

from . import labels
from .checks_tab import checks_tab
from .exemption_tab import exemption_tab
from .figures import attention
from .instructions_tab import instructions_tab
from .location_tab import location_tab
from .loss_pots_tab import loss_pots_tab
from .obligations_tab import obligations_tab
from .optimizer_tab import optimizer_tab
from .page_data import page_data
from .payments_tab import payments_tab
from .security_type_tab import security_type_tab
from .tax_rate_tab import tax_rate_tab
from .tranches_tab import tranches_tab
from .windows import windows

_PLUGIN = Path(__file__).resolve().parents[1]

# id of the element with the data; page.js reads it
DATA_ID = "tax-data"

# In this order: each script uses only what the ones before it left.
# What is entered, and what is calculated with it. Nothing here knows the page, so it can be run without one
CALCULATION = (
    "parsing/entries.js",
    "calculating/cents.js",
    "calculating/lump_sum/lump_sum.js",
    "calculating/loss_pots.js",
    "calculating/exemption.js",
    "calculating/banks.js",
    "calculating/payments/assignment.js",
    "calculating/events.js",
    "calculating/tranches/tranches.js",
    "calculating/sales.js",
    "calculating/checks.js",
    "calculating/results.js",
    "calculating/optimizer/solving.js",
    "calculating/optimizer/sale.js",
    "calculating/optimizer/curves.js",
    "calculating/optimizer/best_sale.js",
    "calculating/optimizer/whole_shares.js",
)
# what is shown of it
RENDERING = (
    "rendering/page.js",
    "rendering/figures.js",
    "rendering/remarks.js",
    "rendering/reference_hint.js",
    "rendering/tax_status.js",
    "rendering/windows.js",
    "rendering/payment_form.js",
    "rendering/payment_window.js",
    "rendering/paid_lines.js",
    "rendering/security_type_tab.js",
    "rendering/location_tab.js",
    "rendering/tax_rate_tab.js",
    "rendering/loss_pots_tab.js",
    "rendering/exemption_tab.js",
    "rendering/obligations_tab.js",
    "rendering/owed_section.js",
    "rendering/payments_tab.js",
    "rendering/tranches_tab.js",
    "rendering/moves_section.js",
    "rendering/optimizer_tab.js",
    "rendering/checks_tab.js",
)


def render_page(results: Results, gui: Gui, file: FileInfo) -> str:
    """
    :param file: the file open in Portfolio Performance; what is entered in the page is kept for it
    """
    formatter = Formatter(gui.format)
    this_year = gui.today.year

    # no heading: Portfolio Performance shows the name of the plugin above the page
    body = markup(
        # shown by page.js once something is entered that Portfolio Performance cannot keep
        notice(labels.NOT_KEPT, kind="warning", data_tax_notice="not-kept", hidden=True),
        tabs(
            [
                _tab(labels.TAB_INSTRUCTIONS, instructions_tab(results, formatter)),
                _tab(labels.TAB_LOCATION, location_tab(results), labels.GROUP_ACCOUNT),
                _tab(labels.TAB_ORDERS, exemption_tab(results, this_year, formatter), labels.GROUP_ACCOUNT),
                _tab(labels.TAB_LOSS_POTS, loss_pots_tab(results, this_year, formatter), labels.GROUP_ACCOUNT),
                _tab(labels.TAB_SECURITY_TYPE, security_type_tab(results, formatter), labels.GROUP_TAXES),
                _tab(labels.TAB_TAX_RATE, tax_rate_tab(results, this_year, formatter), labels.GROUP_TAXES),
                _tab(labels.TAB_OBLIGATIONS, obligations_tab(results, formatter), labels.GROUP_TAXES),
                _tab(labels.TAB_PAYMENTS, payments_tab(results, this_year, formatter), labels.GROUP_TAXES),
                _tab(labels.TAB_TRANCHES, tranches_tab(results, this_year, formatter)),
                _tab(labels.TAB_OPTIMIZER, optimizer_tab(results, this_year, formatter)),
                _tab(labels.TAB_CHECKS, checks_tab(results, formatter)),
            ]
        ),
        windows(results.currencies.base_currency),
        json_block(page_data(results, file, gui), id=DATA_ID),
    )

    return page(
        labels.TITLE,
        body,
        language="en",
        styles=[_read("rendering/page.css")],
        scripts=[_read(name) for name in CALCULATION + RENDERING],
    )


def _tab(label: str, content: Markup, *group: str) -> Tuple[Any, ...]:
    """A tab. One that findings refer to says at its top how many; the tab "Checks" lists them itself."""
    named = {tab for tabs_of_kind in labels.PAGE_TEXTS["findingTabs"].values() for tab in tabs_of_kind}
    has_notice = label in named and label != labels.TAB_CHECKS

    return (label, markup(attention(label), content) if has_notice else content, *group)


def _read(name: str) -> str:
    return (_PLUGIN / name).read_text(encoding="utf-8")
