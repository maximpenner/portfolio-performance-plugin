"""Stage 2: what differs between two lists of transactions.

Takes parsed transactions and returns result objects. Nothing here knows
JSON or HTML.
"""

from .changes import Change, Changes, Field, compare, value_of

__all__ = ["Change", "Changes", "Field", "compare", "value_of"]
