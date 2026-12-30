"""Every text of the page.

The other modules of this folder contain no text of their own, so this is the
one file to change for another wording or another language. The key figures
have the names that are used for margin accounts.
"""

TITLE = "Leverage Key Figures"

# a figure that cannot be calculated
MISSING = "\u2013"
# how far prices may fall until positions are sold: nothing is owed
NEVER = "never"
# the same: it is the case already
REACHED = "reached"

INTRODUCTION = (
    "The key figures of an account with securities bought on credit: what the account is worth, how much "
    "of it is bound as margin, and how much is left before positions are sold. "
    "Nothing of the file open in Portfolio Performance is used; what is entered here is kept."
)
NOT_KEPT = "Portfolio Performance could not keep what is entered here."

# ------------------------------------------------------------------- account

ACCOUNT_HEADING = "Account"

SECURITIES = "Securities"
SECURITIES_HINT = "What all positions are worth together, at today's prices."
LOAN = "Loan"
LOAN_HINT = "Cash that is owed: the negative cash balance, as a figure without a sign."
INITIAL_RATE = "Initial margin in %"
INITIAL_RATE_HINT = "Of the value of the securities: the equity needed to open a position."
MAINTENANCE_RATE = "Maintenance margin in %"
MAINTENANCE_RATE_HINT = "The equity needed to keep a position. The broker names both rates for each security."
CURRENCY = "Currency"
CURRENCY_HINT = "Of the two amounts. It is only shown behind the amounts; nothing is converted."
FALL = "Fall of prices in %"
FALL_HINT = "The table below also shows every figure after all prices fell by this much."

# --------------------------------------------------------------- key figures

FIGURES_HEADING = "Key figures"
NO_RESULT = (
    "These figures are no account. Every field but the currency needs a figure, the securities must be "
    "worth something, the two rates are above 0 % and at most 100 %, and the fall of prices is below 100 %."
)

# the state of the account; one of them is shown
SOLD = (
    "The Excess Liquidity is used up: the equity no longer covers the margin to keep the positions. "
    "The broker can sell positions then, without asking first."
)
WARNED = "The Cushion is below 10 %: little is left before positions are sold."
BLOCKED = (
    "The Available Funds are used up: no new position can be opened. No position is sold as long as the "
    "Excess Liquidity is above zero."
)

NET_LIQUIDATION = "Net Liquidation Value"
EQUITY_WITH_LOAN = "Equity with Loan Value"
GROSS_POSITION = "Gross Position Value"
INITIAL_MARGIN = "Initial Margin"
MAINTENANCE_MARGIN = "Maintenance Margin"
AVAILABLE_FUNDS = "Available Funds"
EXCESS_LIQUIDITY = "Excess Liquidity"
CUSHION = "Cushion"
LEVERAGE = "Leverage"
BUYING_POWER = "Buying Power"
FALL_UNTIL_SOLD = "Prices may fall by"

TABLE_HEADING = "All figures, now and after the fall of prices"
COLUMN_FIGURE = "Key figure"
COLUMN_NOW = "Now"
COLUMN_AFTER_FALL = "After the fall"
COLUMN_MEANING = "What it is"

GROSS_POSITION_MEANING = "The value of all positions: the securities."
LOAN_MEANING = "The cash that is owed. A fall of prices does not change it."
NET_LIQUIDATION_MEANING = "What the account is worth: securities minus loan."
EQUITY_WITH_LOAN_MEANING = (
    "The equity that counts for the margin. With shares and funds only it is the Net Liquidation Value."
)
INITIAL_MARGIN_MEANING = "The equity needed to open the positions: securities times the initial rate."
MAINTENANCE_MARGIN_MEANING = "The equity needed to keep the positions: securities times the maintenance rate."
AVAILABLE_FUNDS_MEANING = (
    "Equity with Loan Value minus Initial Margin. At zero, no new position can be opened."
)
EXCESS_LIQUIDITY_MEANING = (
    "Equity with Loan Value minus Maintenance Margin. At zero, the margin call, positions are sold at once."
)
CUSHION_MEANING = "Excess Liquidity as a part of the Net Liquidation Value."
LEVERAGE_MEANING = "Gross Position Value divided by Net Liquidation Value."
BUYING_POWER_MEANING = (
    "What can still be bought: Available Funds divided by the initial rate. Some brokers show four "
    "times the Available Funds, which is the same at a rate of 25 %."
)
FALL_UNTIL_SOLD_MEANING = (
    "How far all prices may fall until the Excess Liquidity is zero: 1 minus loan divided by "
    "(securities times (1 minus maintenance rate))."
)

# -------------------------------------------------------------------- charts

PARTS_TITLE = "What the value of the securities is made of"
PARTS_INTRODUCTION = (
    "Each bar is the value of the securities: the loan, the equity that is bound as margin, and the equity "
    "that is free. The left bar counts with the margin to keep the positions, the right one with the margin "
    "to open them. A free part below zero means that the equity does not cover the margin."
)
PARTS_KEEP = "To keep the positions"
PARTS_OPEN = "To open the positions"
PARTS_LOAN = "Loan"
PARTS_MARGIN = "Bound as margin"
PARTS_FREE = "Free"
PARTS_X = "Margin"
PARTS_Y = "Amount"

LIQUIDITY_TITLE = "What is left when prices fall"
LIQUIDITY_INTRODUCTION = (
    "Both figures for every fall of prices, with the loan and the rates as entered. Where the Available "
    "Funds reach zero, no new position can be opened. Where the Excess Liquidity reaches zero, positions "
    "are sold."
)
LIQUIDITY_Y = "Amount"

LEVERAGE_TITLE = "Leverage when prices fall"
LEVERAGE_INTRODUCTION = (
    "A fall of prices takes from the equity alone, so the leverage grows. No new position can be opened "
    "from a leverage of 1 divided by the initial rate. Where it reaches the level line, positions are "
    "sold: that leverage is 1 divided by the maintenance rate."
)
LEVERAGE_LIMIT = "Leverage at which positions are sold"

# at the arrows in both charts; {fall} is the fall of prices that leads there
MARK_BLOCKED = "No new position from {fall}"
MARK_SOLD = "Margin call at {fall}: positions are sold"
# the same: the point is reached without any fall
MARK_BLOCKED_REACHED = "No new position: already now"
MARK_SOLD_REACHED = "Margin call: already now"

# along the axes; the unit of the values follows in brackets
FALL_X = "Fall of prices (%)"
