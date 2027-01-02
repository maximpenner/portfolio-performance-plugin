"""Tab 1: every transaction on a timeline, one row per type."""

from render import Formatter, Markup, TimelineGroup, TimelineItem, markup, tiles, timeline
from render import transaction_cells as cells

from calculating import Entry, Listing

from . import labels
from .wording import meant_by


def timeline_tab(listing: Listing, formatter: Formatter, locale: str) -> Markup:
    groups = [
        TimelineGroup(id=kind.value, label=cells.KIND_LABELS[kind], color=cells.KIND_COLORS[kind])
        for kind in listing.kinds
    ]

    return markup(
        tiles(
            [
                (labels.TRANSACTIONS, len(listing.entries)),
                (labels.FIRST, formatter.date(listing.first)),
                (labels.LAST, formatter.date(listing.last)),
            ]
        ),
        timeline(groups, [_item(entry, formatter) for entry in listing.entries], locale=locale),
    )


def _item(entry: Entry, formatter: Formatter) -> TimelineItem:
    transaction = entry.transaction
    subject = cells.subject(transaction)

    return TimelineItem(
        id=transaction.uuid,
        group=transaction.kind.value,
        start=transaction.date_time,
        label=subject,
        when=formatter.date(transaction.date),
        title="%s \u00b7 %s" % (cells.kind(transaction), subject),
        details=cells.details(
            transaction,
            entry.fees,
            entry.taxes,
            entry.reference,
            formatter,
            below_note=[(labels.DETAIL_REFERS_TO, meant_by(reference, formatter)) for reference in entry.refers_to],
        ),
    )
