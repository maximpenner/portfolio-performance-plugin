"""Building HTML without forgetting to escape.

Text is escaped wherever it enters HTML. ``Markup`` marks a string that is
HTML already and must not be escaped again.
"""

import html
from typing import Any

# elements that have no content and no closing tag
_VOID = frozenset(("br", "hr", "img", "input", "link", "meta"))


class Markup(str):
    """A piece of finished HTML."""


def escape(value: Any) -> Markup:
    if isinstance(value, Markup):
        return value
    return Markup(html.escape(str(value), quote=True))


def markup(*parts: Any) -> Markup:
    """Joins parts into one piece of HTML; plain strings are escaped."""
    return Markup("".join(escape(part) for part in parts))


def element(tag: str, *content: Any, **attributes: Any) -> Markup:
    """``element("td", "1 < 2", class_="pp-number")``

    Attribute names: a trailing underscore is dropped (``class_``) and other
    underscores become hyphens (``data_pp_action``). ``None`` and ``False``
    leave an attribute out, ``True`` writes it without a value.
    """
    opening = [tag]

    for name, value in attributes.items():
        if value is None or value is False:
            continue

        name = name.rstrip("_").replace("_", "-")
        opening.append(name if value is True else '%s="%s"' % (name, escape(value)))

    if tag in _VOID:
        return Markup("<%s>" % " ".join(opening))

    return Markup("<%s>%s</%s>" % (" ".join(opening), markup(*content), tag))
