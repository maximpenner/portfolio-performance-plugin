"""The entries that Python calculates with. They are made in the page and count when the plugin is run the next time.

In the tab "Tranches": which shares are in which securities account, and when
they were bought. An entry that does not fit the file is left out: its
transaction may have been changed or deleted since.

In the tab "Tax Rate": the base rate of a year that is not in ``rules.py`` yet.
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any, Dict, Mapping, Optional

from parse import Document, FileInfo, Transaction, TransactionKind

_ZERO = Decimal(0)

# out of these other shares than the oldest can have gone
_LEAVING = (TransactionKind.SECURITY_TRANSFER, TransactionKind.OUTBOUND_DELIVERY)


@dataclass(frozen=True)
class Acquisition:
    """When and for how much delivered shares were bought before they came into the file."""

    on: date
    # of one share with the fees and taxes of the purchase; None: what the delivery says counts
    cost: Optional[Decimal] = None
    currency: Optional[str] = None
    # the Vorabpauschale of one share that was taxed before the delivery, in the same currency
    lump_sums: Decimal = _ZERO


@dataclass(frozen=True)
class Arrangements:
    """What the transactions themselves do not say, by the uuid of the transaction; and the base rates."""

    # A transfer or an outbound delivery that did not take the oldest shares: the uuids of the
    # transactions that had brought the shares it took, and how many of each
    chosen: Mapping[str, Mapping[str, Decimal]] = field(default_factory=dict)
    # an inbound delivery -> the outbound delivery with which its shares left another securities account
    arrivals: Mapping[str, str] = field(default_factory=dict)
    # an inbound delivery -> when its shares were bought
    acquired: Mapping[str, Acquisition] = field(default_factory=dict)
    # by year: 0.0255 for 2.55 %
    base_rates: Mapping[int, Decimal] = field(default_factory=dict)


def file_key(file: FileInfo) -> str:
    """What is entered is kept apart for each file, under this name."""
    return file.path or file.label


def read_arrangements(document: Document) -> Arrangements:
    entered = _mapping(_mapping(_mapping(document.plugin_state).get("files")).get(file_key(document.file)))
    transactions = {transaction.uuid: transaction for transaction in document.transactions}

    chosen: Dict[str, Dict[str, Decimal]] = {}
    for uuid, shares in _mapping(entered.get("transfers")).items():
        if uuid in transactions and transactions[uuid].kind in _LEAVING:
            numbers = {origin: _number(value) for origin, value in _mapping(shares).items()}
            chosen[uuid] = {origin: number for origin, number in numbers.items() if number}

    arrivals: Dict[str, str] = {}
    acquired: Dict[str, Acquisition] = {}
    for uuid, entry in _mapping(entered.get("deliveries")).items():
        delivery = transactions.get(uuid)
        if delivery is None or delivery.kind is not TransactionKind.INBOUND_DELIVERY:
            continue

        source = transactions.get(str(_mapping(entry).get("from")))
        acquisition = _acquisition(_mapping(entry), delivery, document.file.base_currency)
        if source is not None and _can_have_come_from(delivery, source):
            arrivals[uuid] = source.uuid
        elif acquisition is not None:
            acquired[uuid] = acquisition

    return Arrangements(
        chosen=chosen, arrivals=arrivals, acquired=acquired, base_rates=_base_rates(_mapping(entered.get("baseRates")))
    )


def _base_rates(entries: Mapping[str, Any]) -> Dict[int, Decimal]:
    """They can be below zero. A figure of 100 % or more is a mistake."""
    percents = {year: percent for year, percent in entries.items() if year.isdecimal() and _is_figure(percent)}
    return {int(year): Decimal(percent) / 100 for year, percent in percents.items() if abs(percent) < 100}


def _can_have_come_from(delivery: Transaction, source: Transaction) -> bool:
    return (
        source.kind is TransactionKind.OUTBOUND_DELIVERY
        and source.security == delivery.security
        and source.date <= delivery.date
    )


def _acquisition(entry: Mapping[str, Any], delivery: Transaction, currency: str) -> Optional[Acquisition]:
    """
    :param currency: of the file: the amounts are entered in it
    """
    on = _day(entry.get("on"))
    if on is None or on > delivery.date:
        return None

    return Acquisition(
        on=on, cost=_number(entry.get("cost")), currency=currency, lump_sums=_number(entry.get("lumpSums")) or _ZERO
    )


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, dict) else {}


def _is_figure(value: Any) -> bool:
    return isinstance(value, (int, Decimal)) and not isinstance(value, bool)


def _number(value: Any) -> Optional[Decimal]:
    """A figure of the state; None if it is none, or below zero."""
    return Decimal(value) if _is_figure(value) and value >= 0 else None


def _day(value: Any) -> Optional[date]:
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return None
