"""The tab "Location": where the bank of each securities account is, because that decides when a tax is paid."""

from parse import Portfolio
from render import Column, Markup, markup, notice, paragraph, select, table

from calculating import Results

from . import labels
from .figures import scrolling

# picked for a bank; location_tab.js knows the names
_IN_GERMANY = "germany"
_ABROAD = "abroad"


def location_tab(results: Results) -> Markup:
    if not results.booking.steps:
        return notice(labels.NO_TRANSACTIONS)

    return markup(
        paragraph(labels.LOCATION_INTRODUCTION, muted=True),
        scrolling(
            table(
                [Column(labels.PORTFOLIO), Column(labels.LOCATION)],
                [[portfolio.name, _location(portfolio)] for portfolio in results.accounts],
            )
        ),
    )


def _location(portfolio: Portfolio) -> Markup:
    return select(
        # the first one is picked until the script shows what is entered
        [(_IN_GERMANY, labels.IN_GERMANY), (_ABROAD, labels.ABROAD)],
        data_tax_location=portfolio.uuid,
        aria_label="%s: %s" % (labels.LOCATION, portfolio.name),
    )
