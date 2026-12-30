"""Stage 1: the part of the document that only this plugin reads.

Everything else is parsed by the shared ``parse``. Nothing is compared or
judged here.
"""

from .opening import Opening, parse_opening

__all__ = ["Opening", "parse_opening"]
