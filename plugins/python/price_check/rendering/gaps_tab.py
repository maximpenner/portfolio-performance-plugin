"""Tab 3: the long gaps between two prices, of all securities in one table."""

from typing import Any, List

from render import Column, Formatter, Markup, markup, notice, paragraph, table

from calculating import Coverage, Gap, Results

from . import labels
from .cells import count, day

_COLUMNS = (
    Column(labels.SECURITY),
    Column(labels.PRICE_BEFORE),
    Column(labels.NEXT_PRICE),
    Column(labels.GAP_DAYS, numeric=True),
    Column(labels.SHARES_IN_GAP),
)


def gaps_tab(results: Results, formatter: Formatter) -> Markup:
    gaps = results.longest_gaps
    introduction = markup(*(paragraph(text, muted=True) for text in labels.GAPS_INTRODUCTION))

    if not gaps:
        return markup(introduction, notice(labels.NO_LONG_GAPS))

    rows = [_row(coverage, gap, formatter) for coverage, gap in gaps]
    return markup(introduction, table(_COLUMNS, rows, sortable=True))


def _row(coverage: Coverage, gap: Gap, formatter: Formatter) -> List[Any]:
    return [
        coverage.security.name,
        day(gap.start, formatter),
        day(gap.end, formatter),
        count(gap.days, formatter),
        labels.YES if gap.held else labels.NO,
    ]
