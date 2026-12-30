"""Tab "Tabs": the element this page itself is built with."""

from render import Markup, paragraph, tabs

from .example import example, tab


def tabs_tab() -> Markup:
    return tab(
        example(
            "Tabs",
            tabs(
                [
                    ("First", paragraph("Content of the first tab.")),
                    ("Second", paragraph("Content of the second tab.")),
                    ("Third", paragraph("Content of the third tab.")),
                ]
            ),
            "Switch with the mouse or, once a tab has the focus, with the arrow keys. Tabs can be inside tabs.",
        )
    )
