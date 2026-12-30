"""The key figures: the state of the account, the most important ones as tiles, and all of them in a table."""

from render import Column, Markup, element, heading, markup, notice, table, tiles

from . import labels
from .figure_cells import (
    NOTICE_BLOCKED,
    NOTICE_NO_RESULT,
    NOTICE_SOLD,
    NOTICE_WARNED,
    ROW_AFTER_FALL,
    ROW_NOW,
    figure_cell,
)

# every figure of the table: its field in the result of figuresOf() in margin.js, its name, and what it is
_FIGURES = (
    ("securities", labels.GROSS_POSITION, labels.GROSS_POSITION_MEANING),
    ("loan", labels.LOAN, labels.LOAN_MEANING),
    ("netLiquidation", labels.NET_LIQUIDATION, labels.NET_LIQUIDATION_MEANING),
    ("equityWithLoan", labels.EQUITY_WITH_LOAN, labels.EQUITY_WITH_LOAN_MEANING),
    ("initialMargin", labels.INITIAL_MARGIN, labels.INITIAL_MARGIN_MEANING),
    ("maintenanceMargin", labels.MAINTENANCE_MARGIN, labels.MAINTENANCE_MARGIN_MEANING),
    ("availableFunds", labels.AVAILABLE_FUNDS, labels.AVAILABLE_FUNDS_MEANING),
    ("excessLiquidity", labels.EXCESS_LIQUIDITY, labels.EXCESS_LIQUIDITY_MEANING),
    ("cushion", labels.CUSHION, labels.CUSHION_MEANING),
    ("leverage", labels.LEVERAGE, labels.LEVERAGE_MEANING),
    ("buyingPower", labels.BUYING_POWER, labels.BUYING_POWER_MEANING),
    ("fallUntilSold", labels.FALL_UNTIL_SOLD, labels.FALL_UNTIL_SOLD_MEANING),
)


def key_figures() -> Markup:
    return markup(
        heading(labels.FIGURES_HEADING, 2),
        # shown by figure_cells.js: the first if nothing can be calculated, else at most one of the others
        notice(labels.NO_RESULT, kind="warning", data_margin_notice=NOTICE_NO_RESULT, hidden=True),
        notice(labels.SOLD, kind="error", data_margin_notice=NOTICE_SOLD, hidden=True),
        notice(labels.WARNED, kind="warning", data_margin_notice=NOTICE_WARNED, hidden=True),
        notice(labels.BLOCKED, kind="info", data_margin_notice=NOTICE_BLOCKED, hidden=True),
        tiles(
            [
                (labels.NET_LIQUIDATION, figure_cell(ROW_NOW, "netLiquidation")),
                (labels.LEVERAGE, figure_cell(ROW_NOW, "leverage")),
                (labels.EXCESS_LIQUIDITY, figure_cell(ROW_NOW, "excessLiquidity")),
                (labels.CUSHION, figure_cell(ROW_NOW, "cushion")),
                (labels.AVAILABLE_FUNDS, figure_cell(ROW_NOW, "availableFunds")),
                (labels.FALL_UNTIL_SOLD, figure_cell(ROW_NOW, "fallUntilSold")),
            ]
        ),
    )


def all_figures() -> Markup:
    return markup(
        heading(labels.TABLE_HEADING, 2),
        element(
            "div",
            table(
                [
                    Column(labels.COLUMN_FIGURE),
                    Column(labels.COLUMN_NOW, numeric=True),
                    Column(labels.COLUMN_AFTER_FALL, numeric=True),
                    Column(labels.COLUMN_MEANING),
                ],
                [
                    [name, figure_cell(ROW_NOW, field), figure_cell(ROW_AFTER_FALL, field), meaning]
                    for field, name, meaning in _FIGURES
                ],
            ),
            class_="leverage-figures",
        ),
    )
