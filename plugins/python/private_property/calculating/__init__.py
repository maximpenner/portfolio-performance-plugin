"""Stage 2: the household that wants to buy.

Nothing can be calculated here: every figure of the page depends on what is
entered in it, so the calculation runs in the page, by ``budget.js`` of this
folder. What is left for Python is what the page starts with.
"""

from .household import EXAMPLE, Household

__all__ = ["EXAMPLE", "Household"]
