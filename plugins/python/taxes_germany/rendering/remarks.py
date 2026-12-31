"""The field for a remark of the user beside a line of a table; ``remarks.js`` connects it with the entries."""

from render import Markup, text_input

from . import labels


def remark_field(line: str) -> Markup:
    """
    :param line: what the remark is about: a security in a securities account at
        the end of a year (``Row.id``), a securities account in a year
        (``account_id``), what it sold and received in it (``events_id``), or a
        sale, an income or a payment (the uuid of its transaction)
    """
    return text_input(aria_label=labels.REMARK, data_tax_remark=line)
