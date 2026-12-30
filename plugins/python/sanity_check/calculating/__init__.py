"""Stage 2: the checks of the transactions, and what each of them found.

Works on parsed objects only and returns plain result objects. No JSON, no
HTML and no formatting: a module here can be tested without a page.
"""

from dataclasses import dataclass
from datetime import date
from typing import List, Tuple

from calculate import References
from parse import Document

from .duplicates import check_duplicates
from .finding import Check, Finding, Part, Severity
from .form import check_form
from .holdings import check_holdings
from .notes import check_references

__all__ = ["Check", "Finding", "Part", "Results", "Severity", "calculate"]


@dataclass(frozen=True)
class Results:
    # how many transactions were checked
    transactions: int
    # the day the checks take for today
    today: date
    # by check, in the order of ``Check``; of one check the oldest transaction first
    findings: Tuple[Finding, ...]
    # the codes that stand for the transactions
    references: References

    def of(self, check: Check) -> Tuple[Finding, ...]:
        return tuple(finding for finding in self.findings if finding.check is check)

    def count(self, severity: Severity) -> int:
        return sum(1 for finding in self.findings if finding.check.severity is severity)


def calculate(document: Document) -> Results:
    transactions = document.transactions
    today = document.gui.today
    references = References(transactions)

    findings: List[Finding] = []
    for transaction in transactions:
        findings.extend(check_form(transaction, today))
    findings.extend(check_holdings(transactions))
    findings.extend(check_duplicates(transactions))
    findings.extend(check_references(transactions, references))

    order = list(Check)
    # stable: transactions of the same moment stay in the order of the file
    findings.sort(key=lambda finding: (order.index(finding.check), finding.transaction.date_time))

    return Results(transactions=len(transactions), today=today, findings=tuple(findings), references=references)
