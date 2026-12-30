"""Stage 3: the differences as an HTML page.

Takes result objects from ``calculating`` and turns them into text and
elements. Nothing is compared or decided here.
"""

from .page import render_page

__all__ = ["render_page"]
