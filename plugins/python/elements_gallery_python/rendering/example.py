"""An element together with the HTML that makes it.

The HTML is what every language has to produce; the functions of the Python
and of the JavaScript library are only shorter ways to write it.
"""

from typing import Any, Optional

from render import Markup, code, details, heading, markup, paragraph

SOURCE = "HTML"


def example(title: str, shown: Markup, remark: Optional[str] = None) -> Markup:
    """
    :param remark: what cannot be seen: how the element behaves, or what a plugin has to do
    """
    parts: list = [heading(title, level=3)]
    if remark:
        parts.append(paragraph(remark, muted=True))

    return markup(*parts, shown, details(SOURCE, code(_readable(shown))))


def tab(*content: Any) -> Markup:
    return markup(*content)


def _readable(html: str) -> str:
    """One element per line where elements follow each other directly; the text itself is not changed."""
    return html.replace("><", ">\n<")
