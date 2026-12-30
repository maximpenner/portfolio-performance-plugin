"""Stage 2: the key figures of the account.

Nothing can be calculated here: every figure of the page depends on what is
entered in it, so the calculation runs in the page, by ``margin.js`` of this
folder. What is left for Python is what the page starts with.
"""

from .account import EXAMPLE, Account

__all__ = ["EXAMPLE", "Account"]
