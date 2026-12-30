"""The transactions of the document as objects.

Portfolio Performance stores a purchase, a sale and a transfer as two records
that point to each other. The section "transactions" of the document already
has one entry per event; nothing is merged here.
"""

from datetime import date, datetime
from typing import Any, Mapping, Optional, Tuple

from .errors import UnsupportedInput
from .model import (
    Account,
    Money,
    Portfolio,
    Security,
    Transaction,
    TransactionKind,
    Unit,
    UnitKind,
)
from .values import to_date, to_datetime, to_decimal

Entry = Mapping[str, Any]


def parse_transactions(
    raw: Mapping[str, Any],
    securities: Mapping[str, Security],
    accounts: Mapping[str, Account],
    portfolios: Mapping[str, Portfolio],
) -> Tuple[Transaction, ...]:
    """All transactions of the document, oldest first, as Portfolio Performance has ordered them."""
    return tuple(
        _transaction(entry, securities, accounts, portfolios) for entry in raw.get("transactions", [])
    )


def _transaction(
    entry: Entry,
    securities: Mapping[str, Security],
    accounts: Mapping[str, Account],
    portfolios: Mapping[str, Portfolio],
) -> Transaction:
    target_amount = entry.get("targetAmount")

    # field of the transaction -> (the uuid the input names, the objects of the file by uuid)
    references = {
        "security": (entry.get("security"), securities),
        "account": (entry.get("account"), accounts),
        "portfolio": (entry.get("portfolio"), portfolios),
        "target_account": (entry.get("targetAccount"), accounts),
        "target_portfolio": (entry.get("targetPortfolio"), portfolios),
    }

    return Transaction(
        uuid=entry["uuid"],
        kind=_kind(entry),
        date_time=_date_time(entry),
        amount=_money(entry),
        shares=to_decimal(entry.get("shares")),
        target_amount=_money(target_amount) if target_amount else None,
        units=tuple(_unit(unit) for unit in entry.get("units", [])),
        ex_date=_ex_date(entry),
        note=entry.get("note") or None,
        source=entry.get("source") or None,
        dangling=tuple(name for name, (uuid, known) in references.items() if uuid and uuid not in known),
        **{name: known.get(uuid) for name, (uuid, known) in references.items()},
    )


def _kind(entry: Entry) -> TransactionKind:
    try:
        return TransactionKind(entry["type"])
    except (KeyError, ValueError):
        # a type that a newer Portfolio Performance has added
        raise UnsupportedInput(
            "The transaction %s has the type %r, which this library does not know. It knows: %s."
            % (entry.get("uuid"), entry.get("type"), ", ".join(sorted(kind.value for kind in TransactionKind)))
        ) from None


def _date_time(entry: Entry) -> datetime:
    found = to_datetime(entry.get("dateTime"))
    if found is None:
        raise UnsupportedInput("The transaction %s has no date." % entry.get("uuid"))
    return found


def _ex_date(entry: Entry) -> Optional[date]:
    return to_date(entry.get("exDate"))


def _money(entry: Entry) -> Money:
    return Money(to_decimal(entry["amount"]), entry["currency"])


def _unit(unit: Mapping[str, Any]) -> Unit:
    try:
        kind = UnitKind(unit["type"])
    except (KeyError, ValueError):
        raise UnsupportedInput(
            "A transaction has a part of the type %r, which this library does not know. "
            "It knows: %s." % (unit.get("type"), ", ".join(sorted(known.value for known in UnitKind)))
        ) from None

    forex = unit.get("forex")

    return Unit(
        kind=kind,
        amount=Money(to_decimal(unit["amount"]["amount"]), unit["amount"]["currency"]),
        forex=Money(to_decimal(forex["amount"]), forex["currency"]) if forex else None,
        exchange_rate=to_decimal(unit.get("exchangeRate")),
    )
