"""The fields the purchase is entered in, in sections."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Dict, Mapping, Sequence, Tuple, Union

from render import Formatter, Markup, element, fields, section, select, text_input

from calculating import LOSS_COUNTED, LOSS_IGNORED, PAYMENTS_MONTHLY, PAYMENTS_YEARLY, Purchase

from . import labels

# the element around the sections, which page.css keeps in view
ENTRIES_CLASS = "property-entries"

_MOST_MONEY = 10**12
_MOST_PERCENT = 100
# a value that falls by more each year is none
_LARGEST_FALL = -50
_MOST_YEARS = 60


@dataclass(frozen=True)
class Figure:
    """A field for a figure."""

    # under which cells.js hands it to the calculation and keeps it
    name: str
    # the field of ``Purchase`` it starts with
    of: str
    label: str
    hint: str = ""
    # what may stand in it
    lowest: int = 0
    highest: int = _MOST_MONEY
    is_whole: bool = False
    # a year is written without a separator between its thousands
    is_grouped: bool = True


@dataclass(frozen=True)
class Choice:
    """A list to pick from."""

    name: str
    of: str
    label: str
    hint: str
    # value and label of each entry
    options: Tuple[Tuple[str, str], ...]


def _percent(name: str, of: str, label: str, hint: str = "") -> Figure:
    return Figure(name, of, label, hint, highest=_MOST_PERCENT)


def _change(name: str, of: str, label: str, hint: str = "") -> Figure:
    return Figure(name, of, label, hint, lowest=_LARGEST_FALL, highest=_MOST_PERCENT)


# each section: its heading and its fields, in the order of the page
SECTIONS: Sequence[Tuple[str, Sequence[Union[Figure, Choice]]]] = (
    (
        labels.SECTION_PURCHASE,
        (
            Figure("year", "year", labels.YEAR, lowest=1900, highest=2200, is_whole=True, is_grouped=False),
            Figure("land", "land", labels.LAND, labels.LAND_HINT),
            Figure("building", "building", labels.BUILDING, labels.BUILDING_HINT),
            _percent("transferTax", "transfer_tax", labels.TRANSFER_TAX),
            _percent("notary", "notary", labels.NOTARY),
            _percent("agent", "agent", labels.AGENT, labels.AGENT_HINT),
            Figure("equity", "equity", labels.EQUITY, labels.EQUITY_HINT),
        ),
    ),
    (
        labels.SECTION_RENT,
        (
            Figure("area", "area", labels.AREA),
            Figure("rent", "rent", labels.RENT, labels.RENT_HINT),
            _percent("upkeep", "upkeep", labels.UPKEEP, labels.UPKEEP_HINT),
        ),
    ),
    (
        labels.SECTION_TAXES,
        (
            _percent("depreciation", "depreciation", labels.DEPRECIATION, labels.DEPRECIATION_HINT),
            _percent("taxRate", "tax_rate", labels.TAX_RATE, labels.TAX_RATE_HINT),
            Choice(
                "loss", "loss", labels.LOSS, labels.LOSS_HINT, ((LOSS_COUNTED, labels.YES), (LOSS_IGNORED, labels.NO))
            ),
        ),
    ),
    (
        labels.SECTION_LOAN,
        (
            _percent("rate", "rate", labels.RATE),
            _percent("repayment", "repayment", labels.REPAYMENT, labels.REPAYMENT_HINT),
            Figure("years", "years", labels.YEARS, labels.YEARS_HINT, lowest=1, highest=_MOST_YEARS, is_whole=True),
            Choice(
                "payments",
                "payments",
                labels.PAYMENTS,
                labels.PAYMENTS_HINT,
                ((PAYMENTS_MONTHLY, labels.MONTHLY), (PAYMENTS_YEARLY, labels.YEARLY)),
            ),
        ),
    ),
    (
        labels.SECTION_CHANGES,
        (
            _change("rentChange", "rent_change", labels.RENT_CHANGE),
            _change("upkeepChange", "upkeep_change", labels.UPKEEP_CHANGE),
            _change("valueChange", "value_change", labels.VALUE_CHANGE, labels.VALUE_CHANGE_HINT),
        ),
    ),
)


def limits() -> Mapping[str, Mapping[str, Any]]:
    """For ``cells.js``: by the name of each field for a figure what may stand in it, and how it is written."""
    found: Dict[str, Mapping[str, Any]] = {}
    for _, entries_of_section in SECTIONS:
        for entry in entries_of_section:
            if isinstance(entry, Figure):
                found[entry.name] = {
                    "lowest": entry.lowest,
                    "highest": entry.highest,
                    "isWhole": entry.is_whole,
                    "isGrouped": entry.is_grouped,
                }
    return found


def entries(example: Purchase, formatter: Formatter) -> Markup:
    """
    :param example: what stands in the fields as long as nothing else was entered
    """

    def field(entry: Union[Figure, Choice]) -> Markup:
        value = getattr(example, entry.of)

        if isinstance(entry, Choice):
            return select(entry.options, selected=value, id=_id(entry.name), data_property_choice=entry.name)

        # as cells.js writes it again after an entry: no decimals that are not there
        text = formatter.plain(Decimal(value), fewest=0) if entry.is_grouped else str(value)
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
    return "rental-property-" + name
