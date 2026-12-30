"""What a check can find, and the checks there are."""

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import Optional, Tuple

from calculate import Reference
from parse import Transaction


class Severity(Enum):
    # cannot be
    ERROR = "error"
    # can be, but is worth a second look
    WARNING = "warning"


class Check(Enum):
    """In the order in which the page lists them."""

    MISSING_PART = "missing_part"
    UNKNOWN_REFERENCE = "unknown_reference"
    SAME_ACCOUNT = "same_account"
    BELOW_ZERO = "below_zero"
    WRONG_CURRENCY = "wrong_currency"
    COSTS_EXCEED_AMOUNT = "costs_exceed_amount"
    MORE_SHARES_THAN_HELD = "more_shares_than_held"
    DIVIDEND_WITHOUT_SHARES = "dividend_without_shares"
    DUPLICATE = "duplicate"
    IN_THE_FUTURE = "in_the_future"
    NOTHING_BOOKED = "nothing_booked"
    BROKEN_REFERENCE = "broken_reference"

    @property
    def severity(self) -> Severity:
        return Severity.WARNING if self in _WARNINGS else Severity.ERROR


_WARNINGS = (
    Check.DIVIDEND_WITHOUT_SHARES,
    Check.DUPLICATE,
    Check.IN_THE_FUTURE,
    Check.NOTHING_BOOKED,
    Check.BROKEN_REFERENCE,
)


class Part(Enum):
    """A part of a transaction that a finding is about."""

    SECURITY = "security"
    SHARES = "shares"
    AMOUNT = "amount"
    # a fee, a tax or a gross value
    UNIT = "unit"
    PORTFOLIO = "portfolio"
    ACCOUNT = "account"
    TARGET_PORTFOLIO = "target_portfolio"
    TARGET_ACCOUNT = "target_account"


@dataclass(frozen=True)
class Finding:
    check: Check
    transaction: Transaction
    # the parts of the transaction the finding is about; empty if it is about all of it
    parts: Tuple[Part, ...] = ()
    # MORE_SHARES_THAN_HELD: the shares the securities account held before the transaction, and those that
    # leave although they are not there
    held: Optional[Decimal] = None
    missing: Optional[Decimal] = None
    # COSTS_EXCEED_AMOUNT: the fees and taxes together
    costs: Optional[Decimal] = None
    # DUPLICATE: how many transactions are the same, this one included
    count: Optional[int] = None
    # BROKEN_REFERENCE: those in the note that do not stand for one transaction
    references: Tuple[Reference, ...] = ()
