"""The fields that say what a payment was for; ``payment_form.js`` connects them."""

from typing import Tuple

from render import Markup, button, element, select, text_input

from . import labels


def reference_field() -> Markup:
    return text_input(placeholder=labels.REFERENCE_FORM, data_part="reference", aria_label=labels.REFERENCE)


def choice_list() -> Markup:
    """What a payment can have been for: filled by the script that shows it."""
    return select([], data_part="choice", aria_label=labels.ASSIGN_HEADING)


def amount_field() -> Markup:
    return text_input(numeric=True, data_part="amount", aria_label=labels.AMOUNT)


def message_place() -> Markup:
    """What is wrong with what was entered; empty if nothing is."""
    return element("span", class_="pp-negative tax-words", role="status", data_part="message")


def payment_fields() -> Tuple[Markup, Markup, Markup]:
    """Three cells of a line that add a payment to it: its reference, the amount, and the button."""
    return (
        reference_field(),
        amount_field(),
        element("div", button(labels.ADD, data_part="add"), message_place(), class_="tax-line"),
    )
