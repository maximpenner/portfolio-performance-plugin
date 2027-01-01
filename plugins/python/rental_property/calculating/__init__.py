"""Stage 2: the purchase of the property.

Nothing can be calculated here: every figure of the page depends on what is
entered in it, so the calculation runs in the page, by ``plan.js`` of this
folder. What is left for Python is what the page starts with.
"""

from .purchase import (
    EXAMPLE,
    LOSS_COUNTED,
    LOSS_IGNORED,
    PAYMENTS_MONTHLY,
    PAYMENTS_YEARLY,
    Purchase,
    example_for,
)

__all__ = [
    "EXAMPLE",
    "LOSS_COUNTED",
    "LOSS_IGNORED",
    "PAYMENTS_MONTHLY",
    "PAYMENTS_YEARLY",
    "Purchase",
    "example_for",
]
