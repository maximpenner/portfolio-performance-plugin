"""The history of a tranche: every transaction that did something to its shares, as text for its window."""

from typing import List

from calculating.tranches import Event, Tranche
from parse import TransactionKind
from render import Formatter

from . import labels

_INCOMING = (TransactionKind.PURCHASE, TransactionKind.INBOUND_DELIVERY)


def history_lines(tranche: Tranche, formatter: Formatter) -> List[List[str]]:
    """Of each transaction the date, the type, the securities account, the shares it brought, took or moved, and the
    shares of the tranche afterwards. The last one booked comes first."""
    return [_line(event, formatter) for event in reversed(tranche.history)]


def _line(event: Event, formatter: Formatter) -> List[str]:
    transaction = event.transaction
    sending = transaction.portfolio.name
    shares = formatter.shares(event.shares)

    if event.arrived is None:
        portfolios = sending
        shares = ("+" if transaction.kind in _INCOMING else "\u2212") + shares
        afterwards = formatter.shares(event.held)
    else:
        # a transfer: the shares only change their place
        receiving = transaction.target_portfolio.name
        portfolios = labels.FROM_TO % (sending, receiving)
        afterwards = labels.SEPARATOR.join(
            labels.HELD_IN % (name, formatter.shares(held))
            for name, held in ((sending, event.held), (receiving, event.arrived))
        )

    return [
        formatter.date_time(transaction.date_time),
        labels.KIND_LABELS[transaction.kind],
        portfolios,
        shares,
        afterwards,
    ]
