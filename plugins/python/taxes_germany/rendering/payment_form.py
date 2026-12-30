"""The fields that assign a payment to a Vorabpauschale; ``payment_form.js`` connects them."""

from render import Markup, element, select, text_input

from . import labels


def reference_field() -> Markup:
    return text_input(placeholder=labels.REFERENCE_FORM, data_part="reference", aria_label=labels.REFERENCE)


def lump_sum_list() -> Markup:
    """What a payment can have been for, by year and security: filled by the script that shows it."""
    return select([], data_part="lump-sum", aria_label=labels.LUMP_SUM)


def amount_field() -> Markup:
    return text_input(numeric=True, data_part="amount", aria_label=labels.AMOUNT)


def message_place() -> Markup:
    """What is wrong with what was entered; empty if nothing is."""
    return element("span", class_="pp-negative tax-words", role="status", data_part="message")
