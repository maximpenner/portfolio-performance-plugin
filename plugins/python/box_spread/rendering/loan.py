"""The loan the conditions are: its key figures, and the same one price step down and up."""

from render import Column, Markup, heading, markup, notice, paragraph, table, tiles

from . import labels
from .loan_cells import ROW_AS_ENTERED, ROW_STEP_DOWN, ROW_STEP_UP, loan_cell


def loan() -> Markup:
    return markup(
        heading(labels.RESULT_HEADING, 2),
        # shown by loan_cells.js if nothing can be calculated
        notice(labels.NO_RESULT, kind="warning", data_loan="no-result", hidden=True),
        tiles(
            [
                (labels.DAYS, loan_cell(ROW_AS_ENTERED, "days")),
                (labels.PROCEEDS, loan_cell(ROW_AS_ENTERED, "proceeds")),
                (labels.FACE_VALUE, loan_cell(ROW_AS_ENTERED, "faceValue")),
                (labels.INTEREST, loan_cell(ROW_AS_ENTERED, "interest")),
                (labels.RATE, loan_cell(ROW_AS_ENTERED, "rate")),
            ]
        ),
        heading(labels.STEPS_HEADING, 2),
        paragraph(labels.STEPS_INTRODUCTION, muted=True),
        table(
            [
                Column(""),
                Column(labels.FILL_PRICE, numeric=True),
                Column(labels.PROCEEDS, numeric=True),
                Column(labels.INTEREST, numeric=True),
                Column(labels.RATE, numeric=True),
            ],
            [
                _step(labels.ONE_STEP_DOWN, ROW_STEP_DOWN),
                _step(labels.AS_ENTERED, ROW_AS_ENTERED),
                _step(labels.ONE_STEP_UP, ROW_STEP_UP),
            ],
        ),
    )


def _step(label: str, row: str) -> list:
    return [label] + [loan_cell(row, field) for field in ("fillPrice", "proceeds", "interest", "rate")]
