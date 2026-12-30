"""Tab "Notices": remarks set apart from the text."""

from render import Markup, notice

from .example import example, tab


def notices_tab() -> Markup:
    return tab(
        example("Information", notice("An information.")),
        example("Warning", notice("A warning.", kind="warning")),
        example("Error", notice("An error.", kind="error")),
    )
