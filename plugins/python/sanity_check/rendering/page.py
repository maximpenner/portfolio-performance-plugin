"""The page as a whole: the figures at the top, and one section per check."""

from parse import Gui
from render import Formatter, Markup, chip, element, heading, markup, notice, page, paragraph, section, tiles

from calculating import Check, Results, Severity

from . import labels
from .findings import findings_table

def render_page(results: Results, gui: Gui) -> str:
    formatter = Formatter(gui.format)

    # no heading: Portfolio Performance shows the name of the plugin above the page
    if not results.transactions:
        return page(labels.TITLE, paragraph(labels.NO_TRANSACTIONS, muted=True), language="en")

    body = markup(
        tiles(
            [
                (labels.TRANSACTIONS, results.transactions),
                (labels.ERRORS, _figure(results.count(Severity.ERROR), Severity.ERROR)),
                (labels.WARNINGS, _figure(results.count(Severity.WARNING), Severity.WARNING)),
            ]
        ),
        notice(labels.NOTHING_FOUND) if not results.findings else "",
        heading(labels.CHECKS_HEADING, 2),
        *(paragraph(text, muted=True) for text in labels.CHECKS_INTRODUCTION),
        _checks(results, formatter),
    )

    return page(labels.TITLE, body, language="en")


def _figure(count: int, severity: Severity) -> Markup:
    """A count; errors stand out if there are any."""
    if count and severity is Severity.ERROR:
        return element("span", count, class_="pp-negative")
    return markup(count)


def _checks(results: Results, formatter: Formatter) -> Markup:
    """Every check as a closed section; those that found something first, each group in the order of ``Check``."""
    today = formatter.date(results.today)
    # stable: False before True
    in_order = sorted(Check, key=lambda check: not results.of(check))

    return markup(*(_check(check, results, formatter, today) for check in in_order))


def _check(check: Check, results: Results, formatter: Formatter, today: str) -> Markup:
    findings = results.of(check)
    found = chip(len(findings)) if findings else _muted(labels.FOUND_NOTHING)

    return section(
        markup(labels.CHECK_TITLES[check], " ", found, " ", _muted(labels.SEVERITY_LABELS[check.severity])),
        paragraph(labels.CHECK_MEANINGS[check], muted=True),
        findings_table(findings, results.references, formatter, today) if findings else "",
    )


def _muted(text: str) -> Markup:
    return element("span", text, class_="pp-muted")
