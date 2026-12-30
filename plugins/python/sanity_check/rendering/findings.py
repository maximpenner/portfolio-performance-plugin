"""The findings of one check: the transactions as a table, each with what is wrong with it."""

from typing import Any, List, Tuple

from calculate import References
from render import Column, Formatter, Markup, copy_text, table
from render import transaction_cells as cells

from calculating import Check, Finding, Part

from . import labels

# what is wrong stands near the front: the table can be wider than the page
_COLUMNS = (
    Column(cells.DATE),
    Column(cells.TYPE),
    Column(cells.SECURITY),
    Column(labels.COLUMN_FINDING),
    Column(cells.SHARES, numeric=True),
    Column(cells.AMOUNT, numeric=True),
    Column(cells.PORTFOLIO),
    Column(cells.ACCOUNT),
    Column(cells.REFERENCE),
)


def findings_table(
    findings: Tuple[Finding, ...], references: References, formatter: Formatter, today: str
) -> Markup:
    """
    :param references: the codes of the transactions
    :param today: the day the checks took for today, as text
    """
    # the latest on top
    rows = [_row(finding, references, formatter, today) for finding in reversed(findings)]
    return table(_COLUMNS, rows, sortable=True)


def _row(finding: Finding, references: References, formatter: Formatter, today: str) -> List[Any]:
    transaction = finding.transaction

    return [
        cells.date(transaction, formatter),
        cells.kind(transaction),
        cells.security(transaction),
        what_is_wrong(finding, formatter, today),
        cells.shares(transaction, formatter),
        cells.amount(transaction, formatter),
        cells.portfolio(transaction),
        cells.account(transaction),
        copy_text(references.code_of(transaction)),
    ]


def what_is_wrong(finding: Finding, formatter: Formatter, today: str) -> str:
    transaction = finding.transaction
    check = finding.check
    parts = labels.PART_SEPARATOR.join(labels.PART_LABELS[part] for part in finding.parts)

    if check is Check.MISSING_PART:
        return labels.MISSING % parts
    if check is Check.UNKNOWN_REFERENCE:
        return labels.UNKNOWN % parts
    if check is Check.SAME_ACCOUNT:
        return labels.SAME % parts
    if check is Check.BELOW_ZERO:
        return labels.BELOW_ZERO % parts
    if check is Check.WRONG_CURRENCY:
        return " ".join(_wrong_currencies(finding))
    if check is Check.COSTS_EXCEED_AMOUNT:
        return labels.COSTS_EXCEED_AMOUNT % formatter.amount(finding.costs, transaction.amount.currency)
    if check is Check.MORE_SHARES_THAN_HELD:
        return labels.MORE_SHARES_THAN_HELD % (
            transaction.portfolio.name,
            formatter.shares(finding.held),
            formatter.shares(finding.missing),
        )
    if check is Check.DIVIDEND_WITHOUT_SHARES:
        return labels.DIVIDEND_WITHOUT_SHARES
    if check is Check.DUPLICATE:
        return labels.DUPLICATE % finding.count
    if check is Check.IN_THE_FUTURE:
        return labels.IN_THE_FUTURE % today
    if check is Check.BROKEN_REFERENCE:
        return " ".join(_broken_references(finding))

    return labels.NOTHING_BOOKED


def _wrong_currencies(finding: Finding) -> List[str]:
    transaction = finding.transaction
    sentences = []

    if Part.ACCOUNT in finding.parts:
        account = transaction.account
        sentences.append(labels.WRONG_CURRENCY % (transaction.amount.currency, account.name, account.currency))

    if Part.TARGET_ACCOUNT in finding.parts:
        received = transaction.target_amount or transaction.amount
        target = transaction.target_account
        sentences.append(labels.WRONG_TARGET_CURRENCY % (received.currency, target.name, target.currency))

    return sentences


def _broken_references(finding: Finding) -> List[str]:
    return [
        labels.SEVERAL_TRANSACTIONS % (reference.code, len(reference.transactions))
        if reference.transactions
        else labels.NO_SUCH_TRANSACTION % reference.code
        for reference in finding.references
    ]
