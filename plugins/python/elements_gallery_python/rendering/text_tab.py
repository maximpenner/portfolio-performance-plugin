"""Tab "Text": headings, paragraphs, links, colors of gains and losses, chips, code."""

from decimal import Decimal

from render import Formatter, Markup, chip, code, element, heading, markup, paragraph

from .example import example, tab

ADDRESS = "https://www.portfolio-performance.info/"


def text_tab(formatter: Formatter) -> Markup:
    return tab(
        example(
            "Headings",
            markup(heading("Level 1"), heading("Level 2", level=2), heading("Level 3", level=3)),
        ),
        example(
            "Paragraph and link",
            markup(
                paragraph("A paragraph of normal text with a ", element("a", "link", href=ADDRESS), "."),
                paragraph("Muted text for remarks.", muted=True),
            ),
            "A link to the internet is opened by the browser of the system, after a question.",
        ),
        example(
            "Gain and loss",
            paragraph(
                element("span", "+" + formatter.number(Decimal("12.5")), class_="pp-positive"),
                " and ",
                element("span", formatter.number(Decimal("-3.2")), class_="pp-negative"),
            ),
            "The colors the user chose in Portfolio Performance for gains and losses.",
        ),
        example("Chip", paragraph("A security ", chip("DE0000000001"), " with a small label.")),
        example("Code", code('first line\n    second line, indented\n<b>shown as typed</b>')),
    )
