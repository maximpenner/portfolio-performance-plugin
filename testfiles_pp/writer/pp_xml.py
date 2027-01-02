"""Writes a story as a file of Portfolio Performance: XML with id attributes.

The file is written the way Portfolio Performance writes it itself, down to
the last character, so that reading and saving it there changes nothing:

- An object gets a number, ``id``, where it is written first, and is written
  in full there. Wherever it is needed again, only ``reference`` with that
  number is written. The first place is often deep inside another object:
  the first purchase of a cash account contains the securities account,
  which contains all its transactions.
- Money is written in cents, shares and prices in units of 0.00000001.
"""

import uuid
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple, Union
from xml.sax.saxutils import escape

from .story import Booking, Depot, Kind, Security, Story

# the version of the file format this is written in
VERSION = 70

# every object is said to be last changed at this moment; the real moment would change with each run
UPDATED_AT = "2026-01-01T00:00:00Z"

# the ids of the objects in the files are made from this, so that they are the same in each run
_NAMESPACE = uuid.UUID("7d1a52c6-0c1f-4c61-9a7e-5a1e7f6b9d10")

# what Portfolio Performance adds to every file: links to websites and the attributes it knows
_SETTINGS = (Path(__file__).parent / "settings.xml").read_text(encoding="utf-8").rstrip("\n")

_ACCOUNT_TYPES = {
    Kind.DEPOSIT: "DEPOSIT",
    Kind.REMOVAL: "REMOVAL",
    Kind.TAX: "TAXES",
    Kind.TAX_REFUND: "TAX_REFUND",
    Kind.DIVIDEND: "DIVIDENDS",
    Kind.PURCHASE: "BUY",
    Kind.SALE: "SELL",
}
# only in the cash account
_CASH_ONLY = (Kind.DEPOSIT, Kind.REMOVAL, Kind.TAX, Kind.TAX_REFUND, Kind.DIVIDEND)
_PORTFOLIO_TYPES = {
    Kind.PURCHASE: "BUY",
    Kind.SALE: "SELL",
    Kind.INBOUND_DELIVERY: "DELIVERY_INBOUND",
    Kind.OUTBOUND_DELIVERY: "DELIVERY_OUTBOUND",
}


class Text(str):
    """Lines that are written as they are, only indented."""


class Node:
    """An object that Portfolio Performance numbers: written once in full, then referred to."""

    def __init__(self, alias: str, kind: Optional[str] = None) -> None:
        # the name of the element where the object stands in a list
        self.alias = alias
        # the attribute "class", where the name of the element does not say what the object is
        self.kind = kind
        self.fields: List[Tuple[str, "Value"]] = []

    def add(self, name: str, value: "Value") -> "Node":
        self.fields.append((name, value))
        return self


# a value, an object, a list of objects, or lines of XML
Value = Union[str, Node, List[Node], Text]


def to_xml(story: Story) -> str:
    return _Writer().write(_client(story))


# ----------------------------------------------------------------- objects


def _client(story: Story) -> Node:
    ids = _Ids(story.file_name)

    securities = {
        security.name: _security(security, story.quotes[security.name], ids) for security in story.securities
    }

    account = Node("account")
    account_transactions: List[Node] = []
    account.add("uuid", ids.next())
    account.add("name", story.cash_account)
    account.add("currencyCode", story.currency)
    account.add("isRetired", "false")
    account.add("transactions", account_transactions)
    account.add("attributes", Text("<map/>"))
    account.add("updatedAt", UPDATED_AT)

    portfolios: Dict[str, Node] = {}
    portfolio_transactions: Dict[str, List[Node]] = {}
    for depot in story.depots:
        portfolio_transactions[depot.name] = []
        portfolios[depot.name] = (
            Node("portfolio")
            .add("uuid", ids.next())
            .add("name", depot.name)
            .add("isRetired", "false")
            .add("referenceAccount", account)
            .add("transactions", portfolio_transactions[depot.name])
            .add("attributes", Text("<map/>"))
            .add("updatedAt", UPDATED_AT)
        )

    for booking in story.bookings:
        security = securities[booking.security.name] if booking.security else None

        if booking.kind in _CASH_ONLY:
            account_transactions.append(
                _transaction("account-transaction", booking, ids, security, None, _ACCOUNT_TYPES[booking.kind])
            )

        elif booking.kind in (Kind.PURCHASE, Kind.SALE):
            depot = _depot_of(booking)
            entry = Node("crossEntry", "buysell")
            in_portfolio = _transaction(
                "portfolio-transaction", booking, ids, security, entry, _PORTFOLIO_TYPES[booking.kind]
            )
            # the cash side carries the same total, but neither the shares nor the fee and the tax
            in_account = _transaction(
                "account-transaction", booking, ids, security, entry, _ACCOUNT_TYPES[booking.kind], cash_side=True
            )
            entry.add("portfolio", portfolios[depot.name])
            entry.add("portfolioTransaction", in_portfolio)
            entry.add("account", account)
            entry.add("accountTransaction", in_account)
            portfolio_transactions[depot.name].append(in_portfolio)
            account_transactions.append(in_account)

        elif booking.kind is Kind.SECURITY_TRANSFER:
            source, target = _depot_of(booking), booking.target
            if target is None:
                raise ValueError("a transfer needs a receiving securities account")
            entry = Node("crossEntry", "portfolio-transfer")
            sent = _transaction("portfolio-transaction", booking, ids, security, entry, "TRANSFER_OUT")
            received = _transaction("portfolio-transaction", booking, ids, security, entry, "TRANSFER_IN")
            entry.add("portfolioFrom", portfolios[source.name])
            entry.add("transactionFrom", sent)
            entry.add("portfolioTo", portfolios[target.name])
            entry.add("transactionTo", received)
            portfolio_transactions[source.name].append(sent)
            portfolio_transactions[target.name].append(received)

        else:
            depot = _depot_of(booking)
            portfolio_transactions[depot.name].append(
                _transaction("portfolio-transaction", booking, ids, security, None, _PORTFOLIO_TYPES[booking.kind])
            )

    return (
        Node("client")
        .add("version", str(VERSION))
        .add("baseCurrency", story.currency)
        .add("securities", [securities[security.name] for security in story.securities])
        .add("watchlists", [])
        .add("accounts", [account])
        .add("portfolios", [portfolios[depot.name] for depot in story.depots])
        .add("plans", [])
        .add("taxonomies", [])
        .add("dashboards", [])
        .add("properties", [])
        .add("settings", Text(_SETTINGS))
    )


def _security(security: Security, quotes: Iterable[Tuple[date, Decimal]], ids: "_Ids") -> Node:
    node = Node("security")
    node.add("uuid", ids.next())
    node.add("name", security.name)
    node.add("currencyCode", security.currency)
    node.add("isin", security.isin)
    # no source of prices: Portfolio Performance does not look for any online
    node.add("feed", "MANUAL")
    node.add(
        "prices",
        Text(
            "\n".join(
                '<price t="%s" v="%d"/>' % (day.isoformat(), _units(price, 8)) for day, price in sorted(quotes)
            )
        ),
    )
    node.add("attributes", Text("<map/>"))
    node.add("events", [])
    node.add("isRetired", "false")
    node.add("updatedAt", UPDATED_AT)
    return node


def _transaction(
    alias: str,
    booking: Booking,
    ids: "_Ids",
    security: Optional[Node],
    entry: Optional[Node],
    kind: str,
    cash_side: bool = False,
) -> Node:
    node = Node(alias)
    node.add("uuid", ids.next())
    node.add("date", _date_time(booking.when))
    node.add("currencyCode", booking.currency)
    node.add("amount", str(_units(booking.amount, 2)))
    if security is not None:
        node.add("security", security)
    if entry is not None:
        node.add("crossEntry", entry)
    node.add("shares", str(0 if cash_side else _units(booking.shares, 8)))
    if not cash_side:
        units = _units_of(booking)
        if units:
            node.add("units", Text(units))
    node.add("updatedAt", UPDATED_AT)
    node.add("type", kind)
    return node


def _units_of(booking: Booking) -> str:
    """The parts of the total: its value in another currency, its fee, its tax."""
    lines: List[str] = []

    if booking.forex is not None:
        lines += [
            '<unit type="GROSS_VALUE">',
            '  <amount currency="%s" amount="%d"/>' % (booking.currency, _units(booking.gross, 2)),
            '  <forex currency="%s" amount="%d"/>' % (booking.forex.currency, _units(booking.forex.gross, 2)),
            "  <exchangeRate>%s</exchangeRate>" % _plain(booking.forex.rate),
            "</unit>",
        ]

    for kind, amount in (("FEE", booking.fee), ("TAX", booking.tax)):
        if amount:
            lines += [
                '<unit type="%s">' % kind,
                '  <amount currency="%s" amount="%d"/>' % (booking.currency, _units(amount, 2)),
                "</unit>",
            ]

    return "\n".join(lines)


def _depot_of(booking: Booking) -> Depot:
    if booking.depot is None:
        raise ValueError("the booking needs a securities account: %s" % booking.kind.name)
    return booking.depot


# ------------------------------------------------------------------ values


class _Ids:
    """The ids of the objects of one file: made from its name and a count."""

    def __init__(self, file_name: str) -> None:
        self.file_name = file_name
        self.count = 0

    def next(self) -> str:
        self.count += 1
        return str(uuid.uuid5(_NAMESPACE, "%s/%d" % (self.file_name, self.count)))


def _units(value: Decimal, decimals: int) -> int:
    scaled = value.scaleb(decimals)
    if scaled != scaled.to_integral_value():
        raise ValueError("%s has more than %d decimals" % (value, decimals))
    return int(scaled)


def _plain(value: Decimal) -> str:
    return format(value, "f")


def _date_time(when: datetime) -> str:
    # as Java writes it: without the seconds, if there are none
    return when.strftime("%Y-%m-%dT%H:%M:%S" if when.second else "%Y-%m-%dT%H:%M")


# ----------------------------------------------------------------- writing


class _Writer:
    def __init__(self) -> None:
        self.lines: List[str] = []
        # object to its number
        self.numbers: Dict[int, int] = {}

    def write(self, client: Node) -> str:
        self._object("client", client, 0)
        return "\n".join(self.lines)

    def _object(self, name: str, node: Node, depth: int) -> None:
        indent = "  " * depth
        kind = ' class="%s"' % node.kind if node.kind else ""

        if id(node) in self.numbers:
            self.lines.append('%s<%s%s reference="%d"/>' % (indent, name, kind, self.numbers[id(node)]))
            return

        self.numbers[id(node)] = len(self.numbers) + 1
        self.lines.append('%s<%s%s id="%d">' % (indent, name, kind, self.numbers[id(node)]))
        for field_name, value in node.fields:
            self._field(field_name, value, depth + 1)
        self.lines.append("%s</%s>" % (indent, name))

    def _field(self, name: str, value: Value, depth: int) -> None:
        indent = "  " * depth

        if isinstance(value, Node):
            self._object(name, value, depth)
        elif isinstance(value, Text):
            self._lines(name, value.split("\n") if value else [], depth)
        elif isinstance(value, list):
            self._list(name, value, depth)
        else:
            self.lines.append("%s<%s>%s</%s>" % (indent, name, _escape(value), name))

    def _list(self, name: str, nodes: Sequence[Node], depth: int) -> None:
        indent = "  " * depth

        if not nodes:
            self.lines.append("%s<%s/>" % (indent, name))
            return

        self.lines.append("%s<%s>" % (indent, name))
        for node in nodes:
            self._object(node.alias, node, depth + 1)
        self.lines.append("%s</%s>" % (indent, name))

    def _lines(self, name: str, lines: Sequence[str], depth: int) -> None:
        indent = "  " * depth

        if not lines:
            self.lines.append("%s<%s/>" % (indent, name))
            return

        self.lines.append("%s<%s>" % (indent, name))
        self.lines.extend("%s  %s" % (indent, line) for line in lines)
        self.lines.append("%s</%s>" % (indent, name))


def _escape(text: str) -> str:
    # as Portfolio Performance writes text
    return escape(text, {'"': "&quot;", "'": "&apos;"})
