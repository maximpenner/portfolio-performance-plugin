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
    (
        "The key figures of a margin account: what the account is worth, how much of it is bound as margin, and "
        "how much is left before positions are sold."
    ),
    "This plugin does not use the open file. Enter your own figures below. They are saved for the next time.",
)
NOT_KEPT = "Portfolio Performance could not save your entries."

# ------------------------------------------------------------------- account

ACCOUNT_HEADING = "Account"

SECURITIES = "Securities"
SECURITIES_HINT = "The value of all positions together, at today's prices."
LOAN = "Loan"
LOAN_HINT = "The cash you owe: your negative cash balance, entered without the minus sign."
INITIAL_RATE = "Initial margin in %"
INITIAL_RATE_HINT = "The equity you need to open a position, in percent of its value."
MAINTENANCE_RATE = "Maintenance margin in %"
MAINTENANCE_RATE_HINT = "The equity you need to keep a position. Your broker states both rates for each security."
CURRENCY = "Currency"
CURRENCY_HINT = "Only shown next to the amounts. Nothing is converted."
FALL = "Fall of prices in %"
FALL_HINT = "The table below also shows every figure after all prices have fallen by this much."

# --------------------------------------------------------------- key figures

FIGURES_HEADING = "Key figures"
NO_RESULT = (
    "These figures do not describe an account. Fill in every field except the currency. The value of the "
    "securities must be above zero, both rates above 0 % and at most 100 %, and the fall of prices below 100 %."
)

# the state of the account; one of them is shown
SOLD = (
    "The Excess Liquidity is used up: your equity no longer covers the margin needed to keep the positions. The "
    "broker can now sell positions without asking you first."
)
WARNED = "The Cushion is below 10 %: little is left before positions are sold."
BLOCKED = (
    "The Available Funds are used up: you cannot open a new position. Nothing is sold as long as the Excess "
    "Liquidity is above zero."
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
LOAN_MEANING = "The cash you owe. It stays the same when prices fall."
NET_LIQUIDATION_MEANING = "What the account is worth: securities minus loan."
EQUITY_WITH_LOAN_MEANING = (
    "The equity that counts for the margin. If you only hold shares and funds, it equals the Net Liquidation Value."
)
INITIAL_MARGIN_MEANING = "The equity needed to open the positions: securities times the initial rate."
MAINTENANCE_MARGIN_MEANING = "The equity needed to keep the positions: securities times the maintenance rate."
AVAILABLE_FUNDS_MEANING = "Equity with Loan Value minus Initial Margin. At zero, you cannot open a new position."
EXCESS_LIQUIDITY_MEANING = (
    "Equity with Loan Value minus Maintenance Margin. At zero there is a margin call: positions are sold at once."
)
CUSHION_MEANING = "Excess Liquidity as a percentage of the Net Liquidation Value."
LEVERAGE_MEANING = "Gross Position Value divided by Net Liquidation Value."
BUYING_POWER_MEANING = (
    "What you can still buy: Available Funds divided by the initial rate. Some brokers show four times the "
    "Available Funds, which is the same at a rate of 25 %."
)
FALL_UNTIL_SOLD_MEANING = (
    "How far all prices can fall before the Excess Liquidity is zero: 1 minus loan / (securities \u00d7 (1 minus "
    "maintenance rate))."
)

# -------------------------------------------------------------------- charts

PARTS_TITLE = "What the value of the securities is made of"
PARTS_INTRODUCTION = (
    (
        "Each bar shows the value of the securities, split into three parts: the loan, the equity bound as margin, "
        "and the free equity."
    ),
    (
        "The left bar uses the margin needed to keep the positions, the right bar the margin needed to open them. "
        "If the free part is below zero, your equity does not cover the margin."
    ),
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
    "The chart shows what is left as prices fall, with the loan and the rates you entered.",
    (
        "When the Available Funds reach zero, you cannot open a new position. When the Excess Liquidity reaches "
        "zero, positions are sold."
    ),
)
LIQUIDITY_Y = "Amount"

LEVERAGE_TITLE = "Leverage when prices fall"
LEVERAGE_INTRODUCTION = (
    "When prices fall, only your equity shrinks, not the loan. The leverage therefore rises.",
    (
        "You cannot open a new position once the leverage reaches 1 divided by the initial rate. Positions are "
        "sold once it reaches the horizontal line, which is 1 divided by the maintenance rate."
    ),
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
