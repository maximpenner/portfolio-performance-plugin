"""Tab "Panel and button"."""

from render import Markup, button, chip, copy_text, heading, markup, panel, paragraph, section

from .example import example, tab


def panel_tab() -> Markup:
    return tab(
        example(
            "Panel",
            panel(heading("Example AG", level=3), paragraph("A box around content that belongs together.")),
        ),
        example(
            "Section",
            markup(
                section(markup("Closed section", chip("3 entries")), paragraph("Shown after a click on the line.")),
                section("Open section", paragraph("A click on the line hides this text."), opened=True),
            ),
            "A box that opens and closes with a click on its line. Sections can be put into sections.",
        ),
        example(
            "Button",
            paragraph(button("A button")),
            "Only the look. What a click does is up to a script of the plugin.",
        ),
        example(
            "Text to copy",
            paragraph("A reference: ", copy_text("ppta-3f9a2c71")),
            "A click puts the text on the clipboard. The button is green for a moment, or red if that failed.",
        ),
    )
