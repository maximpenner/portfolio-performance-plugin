"""Tab "Input, select and slider": fields to enter something, and the time filter."""

from datetime import date
from decimal import Decimal

from render import Formatter, Markup, fields, long_text_input, paragraph, period_filter, select, slider, text_input

from .example import example, tab

_REMARK = (
    "Only the look. Reading the field and reacting to it is up to a script of the plugin; "
    "Portfolio Performance can keep what was entered, see docs/api/plugin.md."
)


def input_tab(formatter: Formatter) -> Markup:
    return tab(
        example("Input", paragraph(text_input(placeholder="Any text")), _REMARK),
        example(
            "Input for numbers",
            paragraph(text_input(numeric=True, placeholder=formatter.number(Decimal(0)))),
        ),
        example(
            "Input marked as wrong",
            paragraph(text_input(value="12,,5", numeric=True, invalid=True)),
            "A script of the plugin adds the class pp-invalid to text it cannot read.",
        ),
        example(
            "Input for a long text",
            paragraph(
                long_text_input("Remark", "The field shows the first words.\nThe button shows all of it in a window.")
            ),
            "What is typed into the window is in the field at once. A script of the plugin only reads the field.",
        ),
        example("Select", paragraph(select([("a", "First entry"), ("b", "Second entry")], selected="b"))),
        example(
            "Slider",
            paragraph(slider(0, -80, 80)),
            "It shows no figure: a script of the plugin writes the value next to it.",
        ),
        example(
            "Fields with name and remark",
            fields(
                [
                    (
                        "gallery-amount",
                        "Amount",
                        text_input(numeric=True, id="gallery-amount", placeholder=formatter.number(Decimal(0))),
                        "A remark says what the field means.",
                    ),
                    ("gallery-currency", "Currency", text_input(value="EUR", id="gallery-currency"), ""),
                    (
                        "gallery-kind",
                        "Kind",
                        select([("a", "First entry"), ("b", "Second entry")], id="gallery-kind"),
                        "All fields have one width.",
                    ),
                ]
            ),
            "The name, the field and the remark of each field, in three columns.",
        ),
        example(
            "Time filter",
            period_filter(date(2024, 1, 2), date(2024, 11, 20)),
            "The two ends of a period, each a day and a time. The fields are red if the period ends before it "
            "begins, and the button goes back to the first period. A script of the plugin reads the period and "
            "shows what is in it.",
        ),
    )
