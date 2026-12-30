"""Tab "Timeline": entries on a zoomable time axis."""

from datetime import datetime

from render import Formatter, Markup, TimelineGroup, TimelineItem, timeline

from .example import example, tab

# close together at the start, so that they collapse into a number
_DAYS = ((2024, 1, 2), (2024, 1, 3), (2024, 1, 5), (2024, 6, 1), (2024, 11, 20))

_REMARK = (
    "Zoom with the mouse wheel or the buttons, drag to move. A circle shows how many entries are "
    "at its place; hover over it to list them, click it for the details."
)


def timeline_tab(formatter: Formatter, locale: str) -> Markup:
    groups = [
        TimelineGroup("a", "First row", "green"),
        TimelineGroup("b", "Second row", "orange"),
    ]

    items = []
    for index, day in enumerate(_DAYS):
        start = datetime(*day)
        items.append(
            TimelineItem(
                id=str(index),
                group="a" if index < 4 else "b",
                start=start,
                label="Entry %d" % (index + 1),
                when=formatter.date(start.date()),
                title="Entry %d" % (index + 1),
                details=[("Date", formatter.date(start.date())), ("Number", str(index + 1))],
            )
        )

    return tab(example("Timeline", timeline(groups, items, locale=locale), _REMARK))
