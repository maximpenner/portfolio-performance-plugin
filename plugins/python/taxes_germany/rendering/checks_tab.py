"""The tab "Checks": what needs attention, and whether the tranches add up after each transaction and in the end.

``checks_tab.js`` lists the findings, each with the tabs it refers to, and says at the top of these tabs how many
there are; the places for that are made by ``attention()`` in ``figures.py``.
"""

from decimal import Decimal

from parse import TransactionKind
from render import Column, Formatter, Markup, button, element, heading, markup, notice, paragraph, table

from calculating import Results
from calculating.tranches import Step

from . import labels
from .figures import introduction, listed, scrolling


def checks_tab(results: Results, formatter: Formatter) -> Markup:
    return markup(
        heading(labels.FINDINGS_HEADING, 2),
        _findings(),
        heading(labels.COMPARISON_HEADING, 2),
        _comparisons(results, formatter),
        heading(labels.STEPS_HEADING, 2),
        introduction(labels.STEPS_INTRODUCTION),
        _steps(results, formatter) if results.booking.steps else notice(labels.NO_TRANSACTIONS),
    )


def _findings() -> Markup:
    """Which there are depends on what is entered: ``checks_tab.js`` writes a line for each."""
    return markup(
        listed(
            "findings",
            labels.NO_FINDINGS,
            scrolling(
                table(
                    [
                        Column(labels.FINDING),
                        Column(labels.FINDING_ABOUT),
                        Column(labels.FINDING_TABS),
                        Column(labels.FINDING_MORE),
                    ],
                    [],
                )
            ),
        ),
        element("p", button(labels.FORGET, data_tax_part="forget", hidden=True)),
    )


def _comparisons(results: Results, formatter: Formatter) -> Markup:
    if results.compared_on is None:
        return notice(labels.NO_COMPARISON, kind="warning")

    introduction = paragraph(labels.COMPARISON_INTRODUCTION % formatter.date(results.compared_on), muted=True)
    if not results.comparisons:
        return markup(introduction, notice(labels.NOTHING_TO_COMPARE))

    return markup(
        introduction,
        scrolling(
            table(
                [
                    Column(labels.PORTFOLIO),
                    Column(labels.SECURITY),
                    Column(labels.IN_TRANCHES, numeric=True),
                    Column(labels.STATED, numeric=True),
                    Column(labels.RESULT),
                ],
                [
                    [
                        comparison.portfolio.name,
                        comparison.security.name,
                        formatter.shares(comparison.tranches),
                        formatter.shares(comparison.stated),
                        _result(comparison.is_ok),
                    ]
                    for comparison in results.comparisons
                ],
            )
        ),
    )


def _steps(results: Results, formatter: Formatter) -> Markup:
    rows = []

    # numbered as they were booked, the last one on top
    for number, step in reversed(list(enumerate(results.booking.steps, start=1))):
        for position, check in enumerate(step.checks):
            rows.append(
                [
                    # a transfer has two lines: the number and the date stand in the first one
                    number if position == 0 else "",
                    formatter.date_time(step.transaction.date_time) if position == 0 else "",
                    _kind(step, position),
                    check.security.name,
                    check.portfolio.name,
                    _change(step, position, formatter),
                    formatter.shares(check.expected),
                    formatter.shares(check.actual),
                    _result(check.is_ok),
                ]
            )

    return scrolling(
        table(
            [
                Column(labels.NUMBER, numeric=True),
                Column(labels.DATE),
                Column(labels.TRANSACTION),
                Column(labels.SECURITY),
                Column(labels.PORTFOLIO),
                Column(labels.SHARES, numeric=True),
                Column(labels.EXPECTED, numeric=True),
                Column(labels.IN_TRANCHES, numeric=True),
                Column(labels.RESULT),
            ],
            rows,
        )
    )


def _kind(step: Step, position: int) -> str:
    if step.transaction.kind is TransactionKind.SECURITY_TRANSFER:
        return labels.TRANSFER_OUT if position == 0 else labels.TRANSFER_IN
    return labels.KIND_LABELS[step.transaction.kind]


def _change(step: Step, position: int, formatter: Formatter) -> str:
    """The shares of the transaction with a sign: what the securities account of this line gains or loses."""
    shares: Decimal = step.transaction.shares
    is_incoming = step.transaction.kind in (TransactionKind.PURCHASE, TransactionKind.INBOUND_DELIVERY)
    is_receiving_side = step.transaction.kind is TransactionKind.SECURITY_TRANSFER and position == 1

    sign = "+" if is_incoming or is_receiving_side else "\u2212"
    return sign + formatter.shares(shares)


def _result(is_ok: bool) -> Markup:
    if is_ok:
        return element("span", labels.OK, class_="pp-positive")
    return element("span", labels.DIFFERS, class_="pp-negative")
