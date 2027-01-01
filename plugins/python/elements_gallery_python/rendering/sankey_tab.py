"""Tab "Sankey diagram": columns of blocks, and bands between them."""

from decimal import Decimal

from parse import Format
from render import Markup, SankeyBand, SankeyBlock, sankey

from .example import example, tab

_YEARS = ("2022", "2023", "2024")

# id, column, group, label, value, color
_BLOCKS = (
    ("a0", 0, "First group", "Example AG", 4000, "blue"),
    ("b0", 0, "First group", "Example ETF", 6000, "orange"),
    ("a1", 1, "First group", "Example AG", 5200, "blue"),
    ("b1", 1, "First group", "Example ETF", 3500, "orange"),
    ("c1", 1, "Second group", "Example ETF", 3500, "orange"),
    ("b2", 2, "First group", "Example ETF", 5600, "orange"),
    ("c2", 2, "Second group", "Example ETF", 4200, "orange"),
)
# the two blocks, and the width at each of them
_BANDS = (
    (None, "a0", None, 4000),
    (None, "b0", None, 6000),
    ("a0", "a1", 4000, 5200),
    ("b0", "b1", 3000, 3500),
    ("b0", "c1", 3000, 3500),
    ("a1", None, 5200, None),
    ("b1", "b2", 3500, 4200),
    (None, "b2", None, 1400),
    ("c1", "c2", 3500, 4200),
)

_REMARK = (
    "A band can become wider or narrower on its way, and one without a block at an end fades in or out. Hovering "
    "shows the details and brings out everything that belongs together. The button below the diagram shows the values "
    "as a table."
)


def sankey_tab(number_format: Format) -> Markup:
    names = {id_: (label, color) for id_, _, _, label, _, color in _BLOCKS}
    blocks = [
        SankeyBlock(id_, column, label, Decimal(value), group=group, color=color, trace=label)
        for id_, column, group, label, value, color in _BLOCKS
    ]
    bands = [
        SankeyBand(
            names[start or end][0],
            start_block=start,
            end_block=end,
            start=before,
            end=after,
            color=names[start or end][1],
            trace=names[start or end][0],
        )
        for start, end, before, after in _BANDS
    ]

    diagram = sankey(
        _YEARS,
        blocks,
        bands,
        title="Value at the end of each year",
        legend=[("Example AG", "blue"), ("Example ETF", "orange")],
        unit="EUR",
        decimals=0,
        number_format=number_format,
    )
    return tab(example("Sankey diagram", diagram, _REMARK))
