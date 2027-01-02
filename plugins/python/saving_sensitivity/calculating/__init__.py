"""Stage 2: the savings.

Nothing can be calculated here: every figure of the page depends on what is
entered in it, so the calculation runs in the page, by ``savings.js`` of this
folder. What is left for Python is what the page starts with.
"""

from .savings import EXAMPLE, IN_ADVANCE, IN_ARREARS, MONTHLY, QUARTERLY, YEARLY, Savings

__all__ = ["EXAMPLE", "IN_ADVANCE", "IN_ARREARS", "MONTHLY", "QUARTERLY", "YEARLY", "Savings"]
