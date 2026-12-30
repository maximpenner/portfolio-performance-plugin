"""The example of docs/vorabpauschale.md as a file of Portfolio Performance.

An equity fund. Bank P holds it first; 60 shares are moved to bank Q, which sells 30 of them.
"""

from support import BUY, SELL, TRANSFER, account, booking, document, portfolio, security

from builders import quotes
from parse import Document, Transaction, TransactionKind

ETF = security(
    prices=quotes(
        ("2023-01-02", "95"),
        ("2023-12-29", "110"),
        ("2024-01-02", "110"),
        ("2024-12-30", "130"),
        ("2025-01-02", "130"),
        ("2025-05-20", "140"),
    )
)
CASH = account("A")
P = portfolio("P", CASH)
Q = portfolio("Q", account("B"))

FIRST = booking(BUY, "2023-03-10", "100", ETF, P, amount="10000", uuid="first")
SECOND = booking(BUY, "2023-09-12", "50", ETF, P, amount="5400", uuid="second")
TAX = booking(
    TransactionKind.TAX, "2024-01-15", None, ETF, amount="31.31", uuid="tax", account=CASH, note="Vorabpauschale 2023"
)
MOVE = booking(TRANSFER, "2024-06-10", "60", ETF, P, to=Q, uuid="move")
SALE = booking(SELL, "2025-05-20", "30", ETF, Q, amount="4200", uuid="sale")

BOOKINGS = (FIRST, SECOND, TAX, MOVE, SALE)


def example(*others: Transaction, today: str = "2025-06-01", until: Transaction = SALE) -> Document:
    """
    :param others: further transactions
    :param until: the last one of the example that has been booked
    """
    return document(BOOKINGS[: BOOKINGS.index(until) + 1] + others, today)
