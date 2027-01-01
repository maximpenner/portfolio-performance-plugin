"""Stage 2: what each transaction moved, sorted into groups, in the currency of the file.

Works on parsed objects only and returns plain result objects. No JSON, no
HTML and no formatting: it can be tested without a page.

One step cannot be done here: the period, the group and the account are chosen
in the page, so what follows from them is calculated there, by
``statistics.js`` of this folder.
"""

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import Iterator, List, Optional, Tuple

from calculate import Currencies, References, fees_of, taxes_of
from parse import Document, Transaction, TransactionKind

__all__ = ["Flow", "Group", "Results", "calculate"]


class Group(Enum):
    DEPOSITS = "deposits"
    WITHDRAWALS = "withdrawals"
    PURCHASES = "purchases"
    SALES = "sales"
    DIVIDENDS = "dividends"
    INTEREST = "interest"
    FEES = "fees"
    TAXES = "taxes"
    DELIVERIES = "deliveries"


# the group of a transaction, and whether its amount comes in (1) or goes out (-1); transfers between the
# accounts of the file are in none
_GROUPS = {
    TransactionKind.DEPOSIT: (Group.DEPOSITS, 1),
    TransactionKind.REMOVAL: (Group.WITHDRAWALS, -1),
    TransactionKind.PURCHASE: (Group.PURCHASES, -1),
    TransactionKind.SALE: (Group.SALES, 1),
    TransactionKind.DIVIDEND: (Group.DIVIDENDS, 1),
    TransactionKind.INTEREST: (Group.INTEREST, 1),
    TransactionKind.INTEREST_CHARGE: (Group.INTEREST, -1),
    TransactionKind.FEE: (Group.FEES, -1),
    TransactionKind.FEE_REFUND: (Group.FEES, 1),
    TransactionKind.TAX: (Group.TAXES, -1),
    TransactionKind.TAX_REFUND: (Group.TAXES, 1),
    TransactionKind.INBOUND_DELIVERY: (Group.DELIVERIES, 1),
    TransactionKind.OUTBOUND_DELIVERY: (Group.DELIVERIES, -1),
}


@dataclass(frozen=True)
class Flow:
    """What one transaction moved in one group. A purchase with fees has two: the purchase and the fees."""

    transaction: Transaction
    # refers to the transaction, see docs/references.md
    code: str
    group: Group
    # in the currency of the file; below zero: it went out
    amount: Decimal
    # the place of its account in the list of ``Results``
    account: int


@dataclass(frozen=True)
class Results:
    # of the file; all amounts are in it
    currency: str
    # oldest first
    flows: Tuple[Flow, ...]
    # names of the cash accounts, and of the securities accounts of deliveries; by name
    accounts: Tuple[str, ...]
    # currencies without an exchange rate; what was booked in them is not in the flows
    not_counted: Tuple[str, ...]


def calculate(document: Document) -> Results:
    currencies = Currencies(document.file.base_currency, document.exchange_rates)
    references = References(document.transactions)
    booked = [entry for entry in document.transactions if entry.kind in _GROUPS and _account_of(entry) is not None]
    booked.sort(key=lambda entry: entry.date_time)

    accounts = {_account_of(entry).uuid: _account_of(entry).name for entry in booked}
    ordered = sorted(accounts, key=lambda uuid: (accounts[uuid].casefold(), uuid))
    place = {uuid: index for index, uuid in enumerate(ordered)}

    flows: List[Flow] = []
    unknown = set()
    for entry in booked:
        rate = currencies.rate(entry.amount.currency, currencies.base_currency, entry.date)
        if rate is None:
            unknown.add(entry.amount.currency)
            continue
        for group, amount in _amounts_of(entry):
            flows.append(Flow(entry, references.code_of(entry), group, amount * rate, place[_account_of(entry).uuid]))

    return Results(
        currency=currencies.base_currency,
        flows=tuple(flows),
        accounts=tuple(accounts[uuid] for uuid in ordered),
        not_counted=tuple(sorted(name for name in unknown if name)),
    )


def _account_of(transaction: Transaction) -> Optional[object]:
    """The cash account. A delivery has none: its securities account."""
    return transaction.account or transaction.portfolio


def _amounts_of(transaction: Transaction) -> Iterator[Tuple[Group, Decimal]]:
    """Each group the transaction belongs to with its amount, in the currency of the transaction."""
    group, sign = _GROUPS[transaction.kind]
    if transaction.amount.amount:
        yield group, sign * transaction.amount.amount

    # the whole amount of such a transaction is a fee or a tax already
    if group not in (Group.FEES, Group.TAXES):
        for other, amount in ((Group.FEES, fees_of(transaction)), (Group.TAXES, taxes_of(transaction))):
            if amount:
                yield other, -amount
