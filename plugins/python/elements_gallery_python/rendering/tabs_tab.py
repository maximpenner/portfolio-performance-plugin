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
        ),
        example(
            "Tabs in groups",
            tabs(
                [
                    ("Overview", paragraph("A tab that stands for itself.")),
                    ("Accounts", paragraph("The first tab of the group."), "Setup"),
                    ("Rates", paragraph("The second tab of the group."), "Setup"),
                    ("Sales", paragraph("The first tab of another group."), "Results"),
                    ("Totals", paragraph("The second tab of another group."), "Results"),
                ]
            ),
            "Tabs that follow each other with the same group stand under its name.",
        ),
    )
