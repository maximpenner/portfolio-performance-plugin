"""What a tax transaction says itself about the Vorabpauschale it was paid for.

- That it was paid for one: the word "Vorabpauschale" in its note, or in the
  name of the file it was imported from. Without the word it is only a guess.
- The year of the base rate: the one written next to the word, if there is
  one. Otherwise it follows from the booking: a bank in Germany takes the tax
  at the start of the next year, and for a bank abroad it is paid with the tax
  return, one more year later.
- The fund: its security.
- The securities account: the one whose cash account was booked.
"""

import re
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional, Tuple

from parse import Transaction, TransactionKind

from ..accounts import is_booked_beside
from ..lump_sum import LumpSum, Row, rules

_KINDS = (TransactionKind.TAX, TransactionKind.TAX_REFUND)

# banks take the tax in January, some of them a few weeks later
_LAST_MONTH = 4

# also "Vorabpausch." and "VORABPAUSCHALE"
_WORD = re.compile("vorabpausch", re.IGNORECASE)
# four digits on their own, also in "31.12.2020", but not an amount: "2018,40"
_YEAR = re.compile(r"(?<!\d)(20\d\d)(?!\d)(?![.,]\d\d?(?![\d.,]))")


class Obstacle(Enum):
    """Why it is not known for which Vorabpauschale a transaction was paid."""

    NO_SECURITY = "no_security"
    # not at the end of the year
    NOT_HELD = "not_held"
    # the security was in several securities accounts, and none of them uses the cash account
    SEVERAL_ACCOUNTS = "several_accounts"


@dataclass(frozen=True)
class Assignment:
    # the transaction says that it was paid for a Vorabpauschale
    is_named: bool
    # of the Vorabpauschale: the one of its base rate
    year: int
    # booked at the start of the next year, when banks in Germany take the tax
    is_in_time: bool = False
    # What it can have been paid for. Several if securities accounts share a cash account: then the bank
    # booked one amount for all of them. Empty if there is an obstacle
    rows: Tuple[Row, ...] = ()
    obstacle: Optional[Obstacle] = None


def assign(transaction: Transaction, lump_sum: LumpSum, is_abroad: bool = False) -> Optional[Assignment]:
    """None for a transaction that is no tax, or has neither the word nor a security.

    :param is_abroad: the tax is paid with the tax return, and not taken by a bank
    """
    if transaction.kind not in _KINDS:
        return None

    is_named = any(_WORD.search(text) for text in _texts(transaction))
    year = _written_year(transaction) or transaction.date.year - (2 if is_abroad else 1)
    if transaction.security is None:
        return Assignment(is_named, year, obstacle=Obstacle.NO_SECURITY) if is_named else None

    held = [row for row in lump_sum.rows if (row.year, row.security.uuid) == (year, transaction.security.uuid)]
    booked = [row for row in held if is_booked_beside(transaction, row.portfolio)]

    if not held:
        return Assignment(is_named, year, obstacle=Obstacle.NOT_HELD)
    if not booked and len(held) > 1:
        return Assignment(is_named, year, obstacle=Obstacle.SEVERAL_ACCOUNTS)
    return Assignment(is_named, year, _is_in_time(transaction, year), tuple(booked or held))


def _is_in_time(transaction: Transaction, year: int) -> bool:
    return transaction.date.year == year + 1 and transaction.date.month <= _LAST_MONTH


def _texts(transaction: Transaction) -> List[str]:
    """The note, then the name of the file from which the transaction was imported."""
    return [text for text in (transaction.note, transaction.source) if text]


def _written_year(transaction: Transaction) -> Optional[int]:
    booked = transaction.date.year

    for text in _texts(transaction):
        word = _WORD.search(text)
        if word is None:
            continue
        # what follows the word is closer to it than a date at the start of the note
        for place in (text[word.end() :], text):
            years = [int(found) for found in _YEAR.findall(place)]
            for year in years:
                # the Vorabpauschale of a year is not taxed before the next one
                if rules.FIRST_YEAR <= year < booked:
                    return year

    return None
