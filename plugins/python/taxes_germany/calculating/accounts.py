"""What links a securities account with the bookings of a cash account."""

from parse import Portfolio, Transaction


def is_booked_beside(transaction: Transaction, portfolio: Portfolio) -> bool:
    """The transaction was booked in the cash account that the securities account is used with."""
    account = portfolio.reference_account
    return account is not None and transaction.account is not None and account.uuid == transaction.account.uuid
