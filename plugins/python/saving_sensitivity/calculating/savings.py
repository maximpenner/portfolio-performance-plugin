"""What is entered for the savings, and the example the page starts with."""

from dataclasses import dataclass
from decimal import Decimal

# how often something happens, as savings.js reads it
MONTHLY = "monthly"
QUARTERLY = "quarterly"
YEARLY = "yearly"

# when a saving rate is paid: at the start or at the end of its month, quarter or year
IN_ADVANCE = "advance"
IN_ARREARS = "arrears"


@dataclass(frozen=True)
class Savings:
    # what is there on the first day
    initial: Decimal
    # what is paid each time, how often, and when
    saving: Decimal
    saving_interval: str
    timing: str
    # by how much the saving rate rises after each year, in percent
    increase: Decimal
    # per year, in percent, and how often it is credited
    interest: Decimal
    interest_interval: str
    years: int


# made up, with round figures
EXAMPLE = Savings(
    initial=Decimal("10000"),
    saving=Decimal("500"),
    saving_interval=MONTHLY,
    timing=IN_ARREARS,
    increase=Decimal("0"),
    interest=Decimal("5"),
    interest_interval=MONTHLY,
    years=20,
)
