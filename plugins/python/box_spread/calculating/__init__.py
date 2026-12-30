"""Stage 2: the conditions of the loan.

Nothing can be calculated here: every figure of the page depends on what is
entered in it, so the calculation runs in the page, by ``loan.js`` of this
folder. What is left for Python is what the page starts with.
"""

from .conditions import EXAMPLE, Conditions

__all__ = ["EXAMPLE", "Conditions"]
