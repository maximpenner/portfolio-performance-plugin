"""The fields the savings are entered in, in sections."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Mapping, Sequence, Tuple, Union

from render import Formatter, Markup, element, fields, section, select, text_input

from calculating import IN_ADVANCE, IN_ARREARS, MONTHLY, QUARTERLY, YEARLY, Savings

from . import labels

# the element around the sections, which page.css keeps in view
ENTRIES_CLASS = "saving-entries"

_MOST_MONEY = 10**12
_MOST_PERCENT = 100
_MOST_YEARS = 60

_INTERVALS = ((MONTHLY, labels.MONTHLY), (QUARTERLY, labels.QUARTERLY), (YEARLY, labels.YEARLY))
_TIMES = ((IN_ADVANCE, labels.IN_ADVANCE), (IN_ARREARS, labels.IN_ARREARS))


@dataclass(frozen=True)
class Figure:
    """A field for a figure."""

    # under which cells.js hands it to the calculation and keeps it
    name: str
    # the field of ``Savings`` it starts with
    of: str
    label: str
    hint: str = ""
    # what may stand in it
    lowest: int = 0
    highest: int = _MOST_MONEY
    is_whole: bool = False


@dataclass(frozen=True)
class Choice:
    """A list to pick from."""

    name: str
    of: str
    label: str
    hint: str
    # value and label of each entry
    options: Tuple[Tuple[str, str], ...]


# each section: its heading and its fields, in the order of the page
SECTIONS: Sequence[Tuple[str, Sequence[Union[Figure, Choice]]]] = (
    (
        labels.SECTION_SAVINGS,
        (
            Figure("initial", "initial", labels.INITIAL),
            Figure("saving", "saving", labels.SAVING, labels.SAVING_HINT),
            Choice("savingInterval", "saving_interval", labels.SAVING_INTERVAL, "", _INTERVALS),
            Choice("timing", "timing", labels.TIMING, labels.TIMING_HINT, _TIMES),
            Figure("increase", "increase", labels.INCREASE, labels.INCREASE_HINT, highest=_MOST_PERCENT),
        ),
    ),
    (
        labels.SECTION_INTEREST,
        (
            Figure("interest", "interest", labels.INTEREST, highest=_MOST_PERCENT),
            Choice(
                "interestInterval",
                "interest_interval",
                labels.INTEREST_INTERVAL,
                labels.INTEREST_INTERVAL_HINT,
                _INTERVALS,
            ),
        ),
    ),
    (
        labels.SECTION_DURATION,
        (Figure("years", "years", labels.YEARS, lowest=1, highest=_MOST_YEARS, is_whole=True),),
    ),
)


def limits() -> Mapping[str, Mapping[str, Any]]:
    """For ``cells.js``: by the name of each field for a figure what may stand in it."""
    return {
        entry.name: {"lowest": entry.lowest, "highest": entry.highest, "isWhole": entry.is_whole}
        for _, entries_of_section in SECTIONS
        for entry in entries_of_section
        if isinstance(entry, Figure)
    }


def entries(example: Savings, formatter: Formatter) -> Markup:
    """
    :param example: what stands in the fields as long as nothing else was entered
    """

    def field(entry: Union[Figure, Choice]) -> Markup:
        value = getattr(example, entry.of)

        if isinstance(entry, Choice):
            return select(entry.options, selected=value, id=_id(entry.name), data_saving_choice=entry.name)

        # as cells.js writes it again after an entry: no decimals that are not there
        text = formatter.plain(Decimal(value), fewest=0)
        return text_input(value=text, numeric=True, id=_id(entry.name), data_saving_figure=entry.name)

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
    return "saving-sensitivity-" + name
