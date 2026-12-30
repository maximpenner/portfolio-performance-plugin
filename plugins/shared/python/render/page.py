"""Puts a body and the files of its elements into one HTML document."""

import re
from typing import Sequence

from .assets import assets_for, read
from .markup import Markup, escape

_CLOSING_STYLE = re.compile(r"</(style)", re.IGNORECASE)
_CLOSING_SCRIPT = re.compile(r"</(script)", re.IGNORECASE)


def page(
    title: str,
    body: Markup,
    language: str = "en",
    styles: Sequence[str] = (),
    scripts: Sequence[str] = (),
) -> str:
    """A complete page. Styles and scripts are part of it, so it needs no other file.

    :param language: language of the texts in the page, for example "en"
    :param styles: CSS of the plugin itself, as text; added after the styles of the elements
    :param scripts: JavaScript of the plugin itself, as text; run after the scripts of the elements
    """
    assets = assets_for(body, scripts)

    # a closing tag inside the file's text would end the element early
    styles = "".join(
        "<style>%s</style>" % _CLOSING_STYLE.sub(r"<\\/\1", text)
        for text in [read(name) for name in assets.styles] + list(styles)
    )
    # at the end of the body: the elements must exist before their scripts run
    scripts = "".join(
        "<script>%s</script>" % _CLOSING_SCRIPT.sub(r"<\\/\1", text)
        for text in [read(name) for name in assets.scripts] + list(scripts)
    )

    return (
        "<!DOCTYPE html>"
        '<html lang="%s"><head><meta charset="utf-8"><title>%s</title>%s</head>'
        "<body>%s%s</body></html>" % (escape(language), escape(title), styles, body, scripts)
    )
