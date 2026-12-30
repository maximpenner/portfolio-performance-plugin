"""A transaction as the cells of a table and as the details of an entry on a timeline.

It is written the same way in every plugin that lists transactions. A plugin
picks the cells it shows and adds columns of its own.
"""

from decimal import Decimal
from typing import Any, List, Optional, Sequence, Tuple, Union

from parse import Account, Money, Portfolio, Transaction, TransactionKind

from .elements import Cell
from .formatting import Formatter

# the names Portfolio Performance uses, with one for both sides of a transfer
KIND_LABELS = {
    TransactionKind.PURCHASE: "Buy",
    TransactionKind.SALE: "Sell",
    TransactionKind.DIVIDEND: "Dividend",
    TransactionKind.INTEREST: "Interest",
    TransactionKind.INTEREST_CHARGE: "Interest charge",
    TransactionKind.DEPOSIT: "Deposit",
    TransactionKind.REMOVAL: "Withdrawal",
    TransactionKind.FEE: "Fees",
    TransactionKind.FEE_REFUND: "Fees refund",
    TransactionKind.TAX: "Taxes",
    TransactionKind.TAX_REFUND: "Tax refund",
    TransactionKind.CASH_TRANSFER: "Cash transfer",
    TransactionKind.SECURITY_TRANSFER: "Securities transfer",
    TransactionKind.INBOUND_DELIVERY: "Delivery (inbound)",
    TransactionKind.OUTBOUND_DELIVERY: "Delivery (outbound)",
}

# Colors of the palette, see plugins/shared/web/README.md. Types that belong
# together share one; the row or the name says which type it is.
KIND_COLORS = {
    TransactionKind.PURCHASE: "green",
    TransactionKind.SALE: "red",
    TransactionKind.DIVIDEND: "purple",
    TransactionKind.INTEREST: "blue",
    TransactionKind.INTEREST_CHARGE: "blue",
    TransactionKind.DEPOSIT: "teal",
    TransactionKind.REMOVAL: "teal",
    TransactionKind.FEE: "yellow",
    TransactionKind.FEE_REFUND: "yellow",
    TransactionKind.TAX: "orange",
    TransactionKind.TAX_REFUND: "orange",
    TransactionKind.CASH_TRANSFER: "gray",
    TransactionKind.SECURITY_TRANSFER: "gray",
    TransactionKind.INBOUND_DELIVERY: "pink",
    TransactionKind.OUTBOUND_DELIVERY: "pink",
}

# headings of the columns, and names of the lines in the details
DATE = "Date"
TYPE = "Type"
SECURITY = "Security"
SHARES = "Shares"
AMOUNT = "Amount"
PORTFOLIO = "Securities account"
ACCOUNT = "Cash account"
FEES = "Fees"
TAXES = "Taxes"
NOTE = "Note"
# the code that refers to the transaction, see docs/references.md
REFERENCE = "Reference"

# only in the details
EX_DATE = "Ex-date"
ISIN = "ISIN"
TARGET_PORTFOLIO = "To securities account"
TARGET_ACCOUNT = "To cash account"
TARGET_AMOUNT = "Amount received"
SOURCE = "Source"

# between the two accounts of a transfer, and between what was sent and what arrived
TO = " \u2192 "


def date(transaction: Transaction, formatter: Formatter) -> Cell:
    """Dates and figures carry what they are sorted by: as they are written, they do not sort by their text."""
    return Cell(formatter.date_time(transaction.date_time), sort=transaction.date_time)


def kind(transaction: Transaction) -> str:
    return KIND_LABELS[transaction.kind]


def security(transaction: Transaction) -> str:
    return transaction.security.name if transaction.security else ""


def shares(transaction: Transaction, formatter: Formatter) -> Any:
    if transaction.shares is None:
        return ""
    return Cell(formatter.shares(transaction.shares), sort=transaction.shares)


def amount(transaction: Transaction, formatter: Formatter) -> Cell:
    """What was booked; for a transfer that arrived with another amount or currency also what arrived."""
    sent = money(transaction.amount, formatter)

    if transaction.target_amount and transaction.target_amount != transaction.amount:
        sent += TO + money(transaction.target_amount, formatter)

    return Cell(sent, sort=transaction.amount.amount)


def portfolio(transaction: Transaction) -> str:
    return route(transaction.portfolio, transaction.target_portfolio)


def account(transaction: Transaction) -> str:
    return route(transaction.account, transaction.target_account)


def money(value: Optional[Money], formatter: Formatter) -> str:
    return formatter.amount(value.amount, value.currency) if value else ""


def route(source: Union[Account, Portfolio, None], target: Union[Account, Portfolio, None]) -> str:
    """The name of an account; if the transaction leads to another one, both names with an arrow between them."""
    if source and target:
        return source.name + TO + target.name

    return source.name if source else ""


def subject(transaction: Transaction) -> str:
    """The name of the security; for a transaction without one, of the account it is booked in."""
    for named in (transaction.security, transaction.account, transaction.portfolio):
        if named:
            return named.name

    return ""


def details(
    transaction: Transaction,
    fees: Decimal,
    taxes: Decimal,
    reference: str,
    formatter: Formatter,
    below_note: Sequence[Tuple[str, str]] = (),
) -> List[Tuple[str, ...]]:
    """Everything about a transaction, for ``TimelineItem.details``; what it does not have is left out.

    :param fees: contained in the amount, in its currency, like the taxes
    :param reference: the code that stands for the transaction
    :param below_note: lines of the plugin itself, about what the note says
    """
    security = transaction.security
    currency = transaction.amount.currency

    lines = [
        (TYPE, kind(transaction)),
        (DATE, formatter.date_time(transaction.date_time)),
        (EX_DATE, transaction.ex_date and formatter.date(transaction.ex_date)),
        (SECURITY, security and security.name),
        (ISIN, security and security.isin),
        (PORTFOLIO, transaction.portfolio and transaction.portfolio.name),
        (TARGET_PORTFOLIO, transaction.target_portfolio and transaction.target_portfolio.name),
        (ACCOUNT, transaction.account and transaction.account.name),
        (TARGET_ACCOUNT, transaction.target_account and transaction.target_account.name),
        (SHARES, transaction.shares is not None and formatter.shares(transaction.shares)),
        (AMOUNT, money(transaction.amount, formatter)),
        (TARGET_AMOUNT, money(transaction.target_amount, formatter)),
        (FEES, fees and formatter.amount(fees, currency)),
        (TAXES, taxes and formatter.amount(taxes, currency)),
        (NOTE, transaction.note),
        *below_note,
        (SOURCE, transaction.source),
    ]

    return [(label, value) for label, value in lines if value] + [(REFERENCE, reference, "copy")]
