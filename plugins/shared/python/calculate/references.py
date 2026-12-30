"""References to transactions: a short code that stands for one transaction and can be written into any text.

The code of a transaction is "ppta-" and the start of its uuid, which
Portfolio Performance gives it once and never changes.
``plugins/shared/javascript/calculate/references.js`` makes the same codes.
See docs/references.md.
"""

import re
from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Tuple

from parse import Transaction

PREFIX = "ppta-"

# signs of the uuid in a code; more only where two transactions have these in common
LENGTH = 8

_CODE = re.compile(r"(?<![0-9a-z])%s([0-9a-z]+)" % PREFIX, re.IGNORECASE)


@dataclass(frozen=True)
class Reference:
    """A code found in a text."""

    code: str
    # what it stands for: one transaction; none if there is no such transaction, several if the code is too short
    transactions: Tuple[Transaction, ...]

    @property
    def transaction(self) -> Optional[Transaction]:
        """The transaction, if it is clear which one is meant."""
        return self.transactions[0] if len(self.transactions) == 1 else None


class References:
    """The codes of the transactions of a file, and what a code stands for."""

    def __init__(self, transactions: Iterable[Transaction]):
        # start of the uuid, LENGTH signs or all of a shorter one -> uuid without hyphens and transaction
        self._by_start: Dict[str, List[Tuple[str, Transaction]]] = defaultdict(list)

        for transaction in transactions:
            signs = _signs(transaction.uuid)
            self._by_start[signs[:LENGTH]].append((signs, transaction))

    def code_of(self, transaction: Transaction) -> str:
        """The shortest code that stands for this transaction alone."""
        own = _signs(transaction.uuid)
        others = [signs for signs, _ in self._by_start[own[:LENGTH]] if signs != own]

        length = LENGTH
        while length < len(own) and any(other.startswith(own[:length]) for other in others):
            length += 1

        return PREFIX + own[:length]

    def found_in(self, text: Optional[str]) -> Tuple[Reference, ...]:
        """Every code in the text once, in the order in which they are written."""
        codes = dict.fromkeys(found.lower() for found in _CODE.findall(text or ""))
        return tuple(Reference(PREFIX + code, self._matches(code)) for code in codes)

    def _matches(self, code: str) -> Tuple[Transaction, ...]:
        # a code that lost some of its signs has no start here and stands for nothing
        candidates = self._by_start.get(code[:LENGTH], [])
        return tuple(transaction for signs, transaction in candidates if signs.startswith(code))


def _signs(uuid: str) -> str:
    return re.sub("[^0-9a-z]", "", uuid.lower())
