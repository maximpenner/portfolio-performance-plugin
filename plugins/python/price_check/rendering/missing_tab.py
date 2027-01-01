"""Tab 2: the securities with missing prices, each with what is missing."""

from render import Column, Formatter, Markup, element, markup, notice, paragraph, table

from calculating import Coverage, Missing, Results

from . import labels

# the table is inside an element of this class, which page.css gives its looks
MISSING_CLASS = "price-check-missing"

_COLUMNS = (
    Column(labels.SECURITY),
    Column(labels.WHAT_IS_MISSING),
)


def missing_tab(results: Results, formatter: Formatter) -> Markup:
    introduction = paragraph(labels.MISSING_INTRODUCTION, muted=True)
    rows = [
        [coverage.security.name, what_is_missing(coverage, formatter)]
        for coverage in results.securities
        if coverage.missing
    ]

    if not rows:
        return markup(introduction, notice(labels.NOTHING_MISSING))

    return markup(introduction, element("div", table(_COLUMNS, rows, sortable=True), class_=MISSING_CLASS))


def what_is_missing(coverage: Coverage, formatter: Formatter) -> str:
    """One sentence for each place where prices are missing; empty if none are."""
    return " ".join(_sentence(missing, coverage, formatter) for missing in coverage.missing)


def _sentence(missing: Missing, coverage: Coverage, formatter: Formatter) -> str:
    if missing is Missing.ALL:
        return labels.NO_PRICES if coverage.held_from is None else labels.NO_PRICES_WITH_SHARES
    if missing is Missing.AT_THE_START:
        return labels.MISSING_AT_THE_START % (formatter.date(coverage.held_from), formatter.date(coverage.first_price))
    if missing is Missing.IN_BETWEEN:
        return labels.MISSING_IN_BETWEEN % coverage.long_gaps_with_shares

    last_price = formatter.date(coverage.last_price)
    if coverage.held_until is None:
        return labels.MISSING_AT_THE_END_HELD % last_price
    return labels.MISSING_AT_THE_END_SOLD % (formatter.date(coverage.held_until), last_price)
