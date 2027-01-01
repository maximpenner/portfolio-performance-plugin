"""The fields the household is entered in, in sections."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Mapping, Sequence, Tuple

from render import Formatter, Markup, element, fields, section, text_input

from calculating import Household

from . import labels

# the element around the sections, which page.css keeps in view
ENTRIES_CLASS = "property-entries"

_MOST_MONEY = 10**12
_MOST_PERCENT = 100
_MOST_YEARS = 60


@dataclass(frozen=True)
class Figure:
    """A field for a figure."""

    # under which cells.js hands it to the calculation and keeps it
    name: str
    # the field of ``Household`` it starts with
    of: str
    label: str
    hint: str = ""
    # what may stand in it
    lowest: int = 0
    highest: int = _MOST_MONEY
    is_whole: bool = False


def _percent(name: str, of: str, label: str, hint: str = "") -> Figure:
    return Figure(name, of, label, hint, highest=_MOST_PERCENT)


def _years(name: str, of: str, label: str, hint: str = "") -> Figure:
    return Figure(name, of, label, hint, lowest=1, highest=_MOST_YEARS, is_whole=True)


# each section: its heading and its fields, in the order of the page
SECTIONS: Sequence[Tuple[str, Sequence[Figure]]] = (
    (
        labels.SECTION_MONTH,
        (
            Figure("income", "income", labels.INCOME, labels.INCOME_HINT),
            Figure("living", "living", labels.LIVING, labels.LIVING_HINT),
            Figure("running", "running", labels.RUNNING, labels.RUNNING_HINT),
        ),
    ),
    (
        labels.SECTION_PURCHASE,
        (
            Figure("equity", "equity", labels.EQUITY, labels.EQUITY_HINT),
            _percent("transferTax", "transfer_tax", labels.TRANSFER_TAX),
            _percent("notary", "notary", labels.NOTARY),
            _percent("agent", "agent", labels.AGENT, labels.AGENT_HINT),
        ),
    ),
    (
        labels.SECTION_LOAN,
        (
            _years("debtFree", "debt_free", labels.DEBT_FREE, labels.DEBT_FREE_HINT),
            _percent("rate", "rate", labels.RATE),
            _years("years", "years", labels.YEARS),
            _percent("laterRate", "later_rate", labels.LATER_RATE, labels.LATER_RATE_HINT),
        ),
    ),
)


def limits() -> Mapping[str, Mapping[str, Any]]:
    """For ``cells.js``: by the name of each field what may stand in it, and how it is written."""
    return {
        entry.name: {
            "lowest": entry.lowest,
            "highest": entry.highest,
            "isWhole": entry.is_whole,
            # with a separator between the thousands
            "isGrouped": True,
        }
        for _, entries_of_section in SECTIONS
        for entry in entries_of_section
    }


def entries(example: Household, formatter: Formatter) -> Markup:
    """
    :param example: what stands in the fields as long as nothing else was entered
    """

    def field(entry: Figure) -> Markup:
        # as cells.js writes it again after an entry: no decimals that are not there
        text = formatter.plain(Decimal(getattr(example, entry.of)), fewest=0)
        return text_input(value=text, numeric=True, id=_id(entry.name), data_property_figure=entry.name)

    return element(
        "div",
        *(
            section(
                heading,
                fields([(_id(entry.name), entry.label, field(entry), entry.hint) for entry in entries_of_section]),
                opened=True,
            )
            for heading, entries_of_section in SECTIONS
        ),
        class_=ENTRIES_CLASS,
    )


def _id(name: str) -> str:
    return "private-property-" + name
