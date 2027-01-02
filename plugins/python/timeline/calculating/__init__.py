"""Stage 2: the transactions in the order in which they happened.

Works on parsed objects only and returns plain result objects. No JSON, no
HTML and no formatting: a module here can be tested without a page.
"""

from parse import Document

from .listing import KIND_ORDER, Entry, Listing, calculate_listing

__all__ = ["KIND_ORDER", "Entry", "Listing", "calculate"]


def calculate(document: Document) -> Listing:
    return calculate_listing(document.transactions)
