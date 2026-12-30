"""Shared by all Python plugins: the JSON document from Portfolio Performance
as Python objects.

Nothing here adds up, filters or judges anything; that is calculating, and it
belongs to the individual plugin.
"""

from .document import SUPPORTED_API_VERSION, parse_document, read_document
from .errors import UnsupportedInput
from .model import (
    Account,
    Document,
    ExchangeRates,
    FileInfo,
    Format,
    Gui,
    Money,
    Portfolio,
    Quote,
    ReportingPeriod,
    Security,
    StatedPosition,
    StatementOfAssets,
    Transaction,
    TransactionKind,
    Unit,
    UnitKind,
)

__all__ = [
    "SUPPORTED_API_VERSION",
    "UnsupportedInput",
    "parse_document",
    "read_document",
    "Account",
    "Document",
    "ExchangeRates",
    "FileInfo",
    "Format",
    "Gui",
    "Money",
    "Portfolio",
    "Quote",
    "ReportingPeriod",
    "Security",
    "StatedPosition",
    "StatementOfAssets",
    "Transaction",
    "TransactionKind",
    "Unit",
    "UnitKind",
]
