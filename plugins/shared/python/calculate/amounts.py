"""Parts of a transaction's amount."""

from decimal import Decimal

from parse import Transaction, UnitKind


def fees_of(transaction: Transaction) -> Decimal:
    """Fees contained in the transaction, in the transaction's currency."""
    return sum((unit.amount.amount for unit in transaction.units_of(UnitKind.FEE)), Decimal(0))


def taxes_of(transaction: Transaction) -> Decimal:
    """Taxes contained in the transaction, in the transaction's currency."""
    return sum((unit.amount.amount for unit in transaction.units_of(UnitKind.TAX)), Decimal(0))
