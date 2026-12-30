"""The order in which the transactions with shares are booked."""

from collections import defaultdict
from datetime import date
from typing import Dict, Iterable, List, Mapping, Optional

from parse import Portfolio, Transaction, TransactionKind

INCOMING = (TransactionKind.PURCHASE, TransactionKind.INBOUND_DELIVERY)
OUTGOING = (TransactionKind.SALE, TransactionKind.OUTBOUND_DELIVERY)


def moves_shares(transaction: Transaction) -> bool:
    """True for a transaction that brings shares of a security into a securities account or takes them out."""
    return (
        transaction.kind in INCOMING + OUTGOING + (TransactionKind.SECURITY_TRANSFER,)
        and transaction.security is not None
        and transaction.portfolio is not None
        and bool(transaction.shares)
    )


def in_booking_order(
    transactions: Iterable[Transaction], arrivals: Optional[Mapping[str, str]] = None
) -> List[Transaction]:
    """The transactions that move shares: by day; within a day what comes in, then the transfers, then what goes out.

    The time of day cannot be relied on: most transactions have none, and a
    sale or transfer entered by hand has none while the purchase before it,
    read from a document of the bank, has one. Shares cannot leave before
    they came, so this order is the right one for every day that can have
    happened.

    :param arrivals: inbound deliveries whose shares left another securities account with an
        outbound delivery, both by their uuid. The two are booked like a transfer
    """
    linked = dict(arrivals or {})
    # both ends of each such move
    ends = set(linked) | set(linked.values())

    by_day: Dict[date, List[Transaction]] = defaultdict(list)
    for transaction in sorted((t for t in transactions if moves_shares(t)), key=lambda t: t.date_time):
        by_day[transaction.date].append(transaction)

    ordered: List[Transaction] = []
    for day in sorted(by_day):
        of_day = by_day[day]
        moves = [t for t in of_day if t.kind is TransactionKind.SECURITY_TRANSFER or t.uuid in ends]
        ordered.extend(t for t in of_day if t.kind in INCOMING and t.uuid not in ends)
        ordered.extend(_moves_in_order(moves, linked))
        ordered.extend(t for t in of_day if t.kind in OUTGOING and t.uuid not in ends)

    return ordered


def _moves_in_order(moves: List[Transaction], arrivals: Mapping[str, str]) -> List[Transaction]:
    """A move whose shares arrive by another move of the same day comes after that one."""
    ordered: List[Transaction] = []
    waiting = list(moves)

    while waiting:
        receiving = {(_receiver(t).uuid, t.security.uuid) for t in waiting if _receiver(t)}
        still_to_leave = {t.uuid for t in waiting}
        ready = [
            t
            for t in waiting
            if arrivals.get(t.uuid) not in still_to_leave
            and (t.kind in INCOMING or (t.portfolio.uuid, t.security.uuid) not in receiving)
        ]
        # moves in a circle: as they come
        ready = ready or waiting[:1]

        ordered.extend(ready)
        waiting = [t for t in waiting if t not in ready]

    return ordered


def _receiver(move: Transaction) -> Optional[Portfolio]:
    """The securities account a move brings shares into. None if it only takes them out."""
    return move.portfolio if move.kind in INCOMING else move.target_portfolio
