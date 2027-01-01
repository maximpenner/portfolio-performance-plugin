"""The field for a remark of the user beside a line of a table; ``remarks.js`` connects it with the entries."""

from render import Markup, long_text_input

from . import labels


def remark_field(line: str, *names: object) -> Markup:
    """
    :param line: what the remark is about: a security in a securities account at
        the end of a year (``Row.id``), a securities account in a year
        (``account_id``), its loss pots or those of all accounts (``pots_id``), everything that is taxed
        there in it (``events_id``), its losses from elsewhere (``external_id``), a
        tranche (``tranche_id``), or a sale, an income or a payment (the uuid of
        its transaction)
    :param names: of this line, for the heading of the window with the whole remark
    """
    heading = labels.SEPARATOR.join([labels.REMARK, *map(str, names)])
    return long_text_input(heading, aria_label=heading, data_tax_remark=line)
