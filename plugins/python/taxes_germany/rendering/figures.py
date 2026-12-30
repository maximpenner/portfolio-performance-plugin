"""The places in the page that its scripts fill, because what stands there depends on what is entered.

``figures.js`` writes the figures of ``results.js``, the type of each security and
the tax rate into the places made here, and ``tax_status.js`` says when the tax on a
Vorabpauschale is paid, and how it stands, also the one on a sale.
"""

from parse import Security
from render import Markup, element, markup, notice, paragraph

from calculating.lump_sum import Year

from . import labels

# names the totals of all shares that are held
HELD = "held"

# decimals of a figure for one share: prices and what follows from them
PRICE_DECIMALS = 4


def figure(row_id: str, name: str) -> Markup:
    """A place for one figure.

    :param row_id: what it is a figure of: a security in a securities account at
        the end of a year (``Row.id``), or the total of a year (``year_id``), of a
        securities account in it (``account_id``) or of all accounts abroad
        (``abroad_id``); a position or a tranche (``page_data.py``), or ``HELD``;
        a sale, a dividend, interest or a payment (the uuid of its transaction);
        all sales and income of a year (``events_id``), or those of the banks
        abroad (``return_id``); or the loss pots of a year (``pots_id``)
    :param name: a field of its results, see ``results.js``
    """
    return element("span", labels.MISSING, data_tax_row=row_id, data_tax=name)


def year_id(year: int) -> str:
    return str(year)


def account_id(year: int, portfolio_uuid: str) -> str:
    return "%d/%s" % (year, portfolio_uuid)


def abroad_id(year: int) -> str:
    return "abroad/%d" % year


def pots_id(name: str) -> str:
    """
    :param name: of a securities account in a year: ``account_id``
    """
    return "pots/" + name


def events_id(year: int) -> str:
    """The sales of a year, and the dividends and the interest of the banks abroad."""
    return "events/%d" % year


def return_id(year: int) -> str:
    """Those of the banks abroad.

    :param year: the tax return is for it, and is made a year later
    """
    return "return/%d" % year


def received_in(name: str) -> Markup:
    """When the virtual gain of a security is made; missing if there is none.

    :param name: of the security in a securities account and a year (``Row.id``)
    """
    return element("span", labels.MISSING, data_tax_received_in=name)


def paid_in(name: str) -> Markup:
    """When the tax on it is paid: a year, or a January if a bank in Germany takes it. Missing if there is none.

    :param name: the same as for ``received_in``, of the securities account
        (``account_id``) or of all accounts abroad (``abroad_id``)
    """
    return element("span", labels.MISSING, data_tax_paid_in=name)


def due(name: str) -> Markup:
    """The same for a securities account as a sentence; empty without a virtual gain."""
    return element("span", "", data_tax_due=name)


def to_check(name: str) -> Markup:
    """How many securities of a year or of a securities account in it need attention; hidden if none does.

    :param name: ``year_id`` or ``account_id``; of the sales and the income of a year ``events_id``
    """
    return element("span", "", class_="pp-chip tax-to-check", data_tax_attention=name, hidden=True)


def status(row_id: str) -> Markup:
    """How the tax on a Vorabpauschale stands, see ``checks.js``, or on a sale or an income, see ``events.js``.

    :param row_id: ``Row.id``, or the uuid of the transaction
    """
    return element("span", "", class_="pp-chip", data_tax_status=row_id)


def type_name(security: Security) -> Markup:
    """The type of the security, as it is chosen in the tab "Security Type"."""
    return element("span", "", data_tax_type_name=security.uuid)


def tax_free_part(security: Security) -> Markup:
    """The part of the income of the security that is free of tax, in percent."""
    return element("span", labels.MISSING, data_tax_free=security.uuid)


def tax_rate() -> Markup:
    """The tax rate every tab calculates with, in percent."""
    return element("span", labels.MISSING, data_tax_rate=True)


def with_tax_rate(text: str) -> Markup:
    """A paragraph that explains a tab, with the tax rate in place of its "%s"."""
    before, after = text.split("%s")
    return paragraph(before, tax_rate(), after, muted=True)


def with_currency(label: str, currency: str) -> str:
    """The heading of a column of amounts."""
    return labels.IN_CURRENCY % (label, currency)


def course_of(year: Year) -> str:
    """The heading of a year in every tab: what follows from its base rate.

    It stays the same whatever is entered: only the sums behind it change.
    """
    # what cannot be calculated may be there
    is_without_gain = all(row.lump_sum == 0 for held in year.portfolios for row in held.rows)
    text = labels.COURSE_WITHOUT_GAIN if is_without_gain else labels.COURSE_OF_YEAR

    return text % {"year": year.year, "received": year.received_on.year, "return": year.return_paid_in}


def sums(*parts: Markup) -> Markup:
    """Figures behind the name in the line of a section."""
    separated = [piece for part in parts for piece in (labels.SEPARATOR, part)][1:]
    return element("span", *separated, class_="pp-muted")


def sum_of(label: str, row_id: str, name: str, currency: str) -> Markup:
    """One of these figures with its name and its currency."""
    return markup("%s " % label, figure(row_id, name), " %s" % currency)


def listed(name: str, nothing: str, *content: Markup) -> Markup:
    """Something to list, or a notice that there is nothing: ``page.list()`` in ``page.js`` shows one of both."""
    return markup(
        notice(nothing, data_tax_part="no-" + name, hidden=True),
        element("div", *content, data_tax_part=name, hidden=True),
    )


def open_again_notice() -> Markup:
    """Something was entered that Python calculates with: shown by ``page.openAgain()`` in ``page.js``."""
    return notice(labels.OPEN_AGAIN, kind="warning", data_tax_notice="open-again", hidden=True)


def scrolling(*content: Markup) -> Markup:
    """A box for a wide table: it scrolls inside of it, not with the page."""
    return element("div", *content, class_="tax-table")


def words(text: str) -> Markup:
    """A name or a sentence in a table: it may take several lines. Everything else in a table stays in one."""
    return element("span", text, class_="tax-words")
