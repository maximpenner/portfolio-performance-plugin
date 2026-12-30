"""The fields the account is entered in."""

from render import Formatter, Markup, fields, heading, markup, text_input

from calculating import Account

from . import labels

# each field: its name for figure_cells.js, what it is called, and what it means
_AMOUNTS = (
    ("securities", labels.SECURITIES, labels.SECURITIES_HINT),
    ("loan", labels.LOAN, labels.LOAN_HINT),
)
_RATES = (
    ("initialRate", labels.INITIAL_RATE, labels.INITIAL_RATE_HINT),
    ("maintenanceRate", labels.MAINTENANCE_RATE, labels.MAINTENANCE_RATE_HINT),
)
_TEXTS = (("currency", labels.CURRENCY, labels.CURRENCY_HINT),)
_FALLS = (("fall", labels.FALL, labels.FALL_HINT),)


def account(example: Account, formatter: Formatter) -> Markup:
    values = {
        "securities": example.securities,
        "loan": example.loan,
        "initialRate": example.initial_rate,
        "maintenanceRate": example.maintenance_rate,
        "fall": example.fall,
    }
    texts = {"currency": example.currency}

    def figure(name: str) -> Markup:
        return text_input(
            value=formatter.plain(values[name]), numeric=True, id=_id(name), data_margin_figure=name
        )

    def text(name: str) -> Markup:
        return text_input(value=texts[name], id=_id(name), data_margin_text=name)

    return markup(
        heading(labels.ACCOUNT_HEADING, 2),
        fields(
            [(_id(name), label, figure(name), hint) for name, label, hint in _AMOUNTS + _RATES]
            + [(_id(name), label, text(name), hint) for name, label, hint in _TEXTS]
            + [(_id(name), label, figure(name), hint) for name, label, hint in _FALLS]
        ),
    )


def _id(name: str) -> str:
    return "leverage-" + name
