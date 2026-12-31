"""The page as a whole: what is chosen, the chart, and what the script of the page needs."""

from pathlib import Path
from typing import Any, List

from parse import FileInfo, Gui
from render import details, markup, net_worth_notices, notice, page, paragraph

from calculating import Results

from . import labels
from .asset_choice import asset_choice, asset_data
from .net_worth_chart import net_worth_chart

_PLUGIN = Path(__file__).resolve().parents[1]

# the script of the page uses the calculation
SCRIPTS = ("calculating/conversion.js", "rendering/page.js")


def render_page(results: Results, gui: Gui, file: FileInfo) -> str:
    """
    :param file: the file open in Portfolio Performance; what is chosen in the page is kept for it
    """
    # no heading: Portfolio Performance shows the name of the plugin above the page
    return page(
        labels.TITLE,
        markup(*_content(results, gui, file)),
        language="en",
        styles=[_read("rendering/page.css")],
        # without an asset nothing can be chosen
        scripts=[_read(name) for name in SCRIPTS] if results.assets else [],
    )


def _content(results: Results, gui: Gui, file: FileInfo) -> List[Any]:
    notices = net_worth_notices(results.days, results.left_out_since, results.net_worth.not_counted)
    if not results.days:
        return notices

    content: List[Any] = [
        paragraph(labels.INTRODUCTION, muted=True),
        paragraph(labels.AXES % results.currency, muted=True),
        *notices,
    ]

    if results.assets:
        # shown by page.js if the choice cannot be kept
        content.append(notice(labels.NOT_KEPT, kind="warning", data_asset="not-kept", hidden=True))
        content.append(asset_choice(results.assets))
    else:
        content.append(notice(labels.NO_ASSET))

    content.append(net_worth_chart(results, gui.format))

    if results.without_price:
        content.append(
            details(
                labels.WITHOUT_PRICE,
                paragraph(labels.WITHOUT_PRICE_REASON, muted=True),
                paragraph(", ".join(results.without_price)),
            )
        )
    if results.assets:
        content.append(asset_data(results.assets, file, gui.format))

    return content


def _read(name: str) -> str:
    return (_PLUGIN / name).read_text(encoding="utf-8")
