"""The fields the conditions are entered in."""

from render import Formatter, Markup, element, fields, heading, markup, text_input

from calculating import Conditions

from . import labels

# each field: its name for loan_cells.js, what it is called, and what it means
_FIGURES = (
    ("upperStrike", labels.UPPER_STRIKE, labels.UPPER_STRIKE_HINT),
    ("lowerStrike", labels.LOWER_STRIKE, labels.LOWER_STRIKE_HINT),
    ("multiplier", labels.MULTIPLIER, labels.MULTIPLIER_HINT),
    ("fees", labels.FEES, labels.FEES_HINT),
)
_TEXTS = (("currency", labels.CURRENCY, labels.CURRENCY_HINT),)
_DAYS = (
    ("start", labels.START, labels.START_HINT),
    ("expiry", labels.EXPIRY, labels.EXPIRY_HINT),
)
_PRICES = (
    ("fillPrice", labels.FILL_PRICE, labels.FILL_PRICE_HINT),
    ("priceStep", labels.PRICE_STEP, labels.PRICE_STEP_HINT),
)


def conditions(example: Conditions, formatter: Formatter) -> Markup:
    values = {
        "upperStrike": example.upper_strike,
        "lowerStrike": example.lower_strike,
        "multiplier": example.multiplier,
        "fees": example.fees,
        "fillPrice": example.fill_price,
        "priceStep": example.price_step,
    }
    texts = {"currency": example.currency}
    days = {"start": example.start, "expiry": example.expiry}

    def figure(name: str) -> Markup:
        return text_input(
            value=formatter.plain(values[name]), numeric=True, id=_id(name), data_loan_figure=name
        )

    def text(name: str) -> Markup:
        return text_input(value=texts[name], id=_id(name), data_loan_text=name)

    def day(name: str) -> Markup:
        # the browser shows a day in its own way; its value is always year-month-day
        return element(
            "input", type="date", value=days[name].isoformat(), class_="pp-input", id=_id(name), data_loan_day=name
        )

    return markup(
        heading(labels.CONDITIONS_HEADING, 2),
        fields(
            [(_id(name), label, figure(name), hint) for name, label, hint in _FIGURES]
            + [(_id(name), label, text(name), hint) for name, label, hint in _TEXTS]
            + [(_id(name), label, day(name), hint) for name, label, hint in _DAYS]
            + [(_id(name), label, figure(name), hint) for name, label, hint in _PRICES]
        ),
    )


def _id(name: str) -> str:
    return "box-spread-" + name
