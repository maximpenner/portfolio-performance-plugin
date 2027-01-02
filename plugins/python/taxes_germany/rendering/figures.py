"""The places in the page that its scripts fill, because what stands there depends on what is entered.

``figures.js`` writes the figures of ``results.js``, the accounts in a sum, the type
of each security and the tax rate into the places made here, and ``tax_status.js`` says when the tax on a
Vorabpauschale is paid, and how it stands, also the one on a sale, a dividend and
interest.
"""

from typing import Sequence, Tuple, Union

from parse import Portfolio, Security
from render import Markup, element, key_values, markup, notice, paragraph

from calculating.lump_sum import Year

from . import labels

# names the totals of all shares that are held
HELD = "held"

# decimals of a figure for one share: prices and what follows from them
PRICE_DECIMALS = 4


def figure(row_id: str, name: str) -> Markup:
    """A place for one figure.

    :param row_id: what it is a figure of: a security in a securities account at
        the end of a year (``Row.id``), or the total of a year (``year_id``) or of a
        securities account in it (``account_id``); a position or a tranche
        (``page_data.py``), or ``HELD``; a sale, a dividend, interest or a payment
        (the uuid of its transaction); losses from elsewhere (``external_id``);
        all that is taxed in a year or at a
        securities account in it (``events_id``); the loss pots and the
        exemption order of a year (``pots_id``); or the exemption orders of all
        securities accounts in a year (``orders_id``)
    :param name: a field of its results, see ``results.js``
    """
    return element("span", labels.MISSING, data_tax_row=row_id, data_tax=name)


def account_line(held: Portfolio, figures_of_year: Markup) -> Markup:
    """What stands in the line of the section of a securities account. The script says whether it is abroad."""
    return markup(
        held.name,
        # one element: the line of a section leaves room between two
        element(
            "span",
            figures_of_year,
            element("span", labels.SEPARATOR, labels.ABROAD, data_tax_abroad=held.uuid, hidden=True),
            class_="pp-muted",
        ),
    )


def year_id(year: int) -> str:
    return str(year)


def account_id(year: int, portfolio_uuid: str) -> str:
    return "%d/%s" % (year, portfolio_uuid)


def pots_id(name: str) -> str:
    """
    :param name: of a securities account in a year: ``account_id``; of all of them together: ``year_id``
    """
    return "pots/" + name


def years_with_pots(first_year: int, this_year: int) -> range:
    """The years of a securities account that have loss pots, the oldest first.

    The last one is the next year: it shows what is carried into it. ``gone()`` in ``entries.js`` and ``bankOf()``
    in ``banks.js`` have the same years.

    :param first_year: of the account, see ``Results.first_years``
    """
    return range(min(first_year, this_year), this_year + 2)


def orders_id(year: int) -> str:
    """The exemption orders of all securities accounts together in a year."""
    return "orders/%d" % year


def accounts_in(name: str) -> Markup:
    """The names of the securities accounts that have an amount in the sums of a year; empty if none has.

    :param name: of the loss pots of all securities accounts together (``pots_id`` of a ``year_id``), or of their
        exemption orders (``orders_id``)
    """
    return element("span", "", class_="tax-words", data_tax_accounts=name)


def tranche_id(acquisition: str) -> str:
    """Names a tranche for its remark, also after a sale changed its place or a transfer its securities account.

    :param acquisition: the uuid of the transaction that brought the shares
    """
    return "tranche/" + acquisition


def external_id(name: str) -> str:
    """The losses from elsewhere that are entered for a securities account in a year, where they are taxed.

    :param name: of the securities account in the year: ``account_id``
    """
    return "external/" + name


def events_id(name: str) -> str:
    """Everything that is taxed: each Vorabpauschale whose virtual gain is made then, the sales and the income.

    :param name: of a year (``year_id``), or of a securities account in it (``account_id``)
    """
    return "events/" + name


def received_in(name: str) -> Markup:
    """When the virtual gain of a security is made; missing if there is none.

    :param name: of the security in a securities account and a year (``Row.id``)
    """
    return element("span", labels.MISSING, data_tax_received_in=name)


def paid_in(name: str) -> Markup:
    """When the tax on it is paid: a year, or a January if a bank in Germany takes it. Missing if there is none.

    :param name: the same as for ``received_in``, or of the securities account
        (``account_id``)
    """
    return element("span", labels.MISSING, data_tax_paid_in=name)


def due(name: str) -> Markup:
    """The same for a securities account as a sentence; empty without a virtual gain."""
    return element("span", "", data_tax_due=name)


def to_check(name: str) -> Markup:
    """How many securities of a year or of a securities account in it need attention; hidden if none does.

    :param name: ``year_id`` or ``account_id``; of all that is taxed ``events_id``
    """
    return element("span", "", class_="pp-chip tax-to-check", data_tax_attention=name, hidden=True)


def attention(tab: str) -> Markup:
    """How many findings refer to a tab, at its top; hidden if none does. ``checks_tab.js`` writes it.

    :param tab: its name, as ``findingTabs`` in ``labels.PAGE_TEXTS`` has it
    """
    return notice("", kind="warning", data_tax_notice="attention", data_tax_tab=tab, hidden=True)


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
    """Both tax rates in one, in percent: what estimates are calculated with, and what the texts name."""
    return element("span", labels.MISSING, data_tax_rate=True)


def introduction(parts: Sequence[Union[str, Sequence[Tuple[str, str]]]]) -> Markup:
    """What explains a tab or a window: paragraphs, and between them names with their meanings, in two columns."""
    return markup(
        *(
            paragraph(_with_tax_rate(part), muted=True)
            if isinstance(part, str)
            else key_values((name, _with_tax_rate(meaning)) for name, meaning in part)
            for part in parts
        )
    )


def _with_tax_rate(text: str) -> Markup:
    """The text, with the tax rate in place of its "%s" if it has one."""
    before, found, after = text.partition("%s")
    return markup(before, tax_rate(), after) if found else markup(text)


def with_currency(label: str, currency: str) -> str:
    """The heading of a column of amounts."""
    return labels.IN_CURRENCY % (label, currency)


def course_of(year: Year) -> str:
    """The heading of a year in the tab "Vorabpauschale": what follows from its base rate.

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


def owed_and_paid(row_id: str, currency: str) -> Tuple[Markup, ...]:
    """The sums of a year, or of a securities account in it, in the tab "Taxable Events"."""
    names = ((labels.TAX_OWED, "tax"), (labels.TAX_PAID, "paid"), (labels.OPEN, "open"))
    return tuple(sum_of(label, row_id, name, currency) for label, name in names)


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
