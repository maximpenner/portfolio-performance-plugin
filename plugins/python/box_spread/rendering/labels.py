"""Every text of the page.

The other modules of this folder contain no text of their own, so this is the
one file to change for another wording or another language.
"""

TITLE = "Box Spread"

# a figure that cannot be calculated
MISSING = "\u2013"

INTRODUCTION = (
    (
        "Selling a box spread is a way to borrow money. You receive the price of the box now, and you pay back the "
        "difference between its two strikes at expiry. The difference between these two amounts is the interest."
    ),
    "This plugin does not use the open file. Enter your own figures below. They are saved for the next time.",
)
NOT_KEPT = "Portfolio Performance could not save your entries."

# ---------------------------------------------------------------- conditions

CONDITIONS_HEADING = "Conditions"

UPPER_STRIKE = "Upper strike"
UPPER_STRIKE_HINT = "The higher strike price of the box, in points."
LOWER_STRIKE = "Lower strike"
LOWER_STRIKE_HINT = "The lower strike price. You pay back the difference between the two at expiry."
MULTIPLIER = "Multiplier"
MULTIPLIER_HINT = "What one point is worth in money."
FEES = "Fees"
FEES_HINT = "The fees for the whole trade. They reduce what you receive."
CURRENCY = "Currency"
CURRENCY_HINT = "Only shown next to the amounts. Nothing is converted."
START = "Start"
START_HINT = "The day you receive the money."
EXPIRY = "Expiry"
EXPIRY_HINT = "The day you pay it back."
FILL_PRICE = "Fill price"
FILL_PRICE_HINT = "The price you sell the box for, in points."
PRICE_STEP = "Price step"
PRICE_STEP_HINT = "The table below also shows the result one step below and one step above the fill price."

# ------------------------------------------------------------------- results

RESULT_HEADING = "Loan"
NO_RESULT = (
    "These conditions do not describe a loan. Fill in every field except the currency. The upper strike must be "
    "above the lower one, the expiry must be after the start, and something must be left of the fill price after "
    "the fees."
)

DAYS = "Days"
PROCEEDS = "Received at the start"
FACE_VALUE = "Paid back at expiry"
INTEREST = "Interest"
RATE = "Interest rate per year"

STEPS_HEADING = "One price step down and up"
STEPS_INTRODUCTION = (
    "With a lower fill price you receive less but pay back the same amount, so the interest rate is higher."
)
ONE_STEP_DOWN = "One step down"
AS_ENTERED = "As entered"
ONE_STEP_UP = "One step up"

# --------------------------------------------------------------------- chart

CURVE_TITLE = "Fill price for an interest rate"
CURVE_INTRODUCTION = (
    "The fill price that leads to each interest rate, with the other conditions as you entered them. The two lines "
    "cross at the rate of the fill price you entered."
)
CURVE_SERIES = "Fill price for this rate"
CURVE_ENTERED = "Fill price entered"
# along the axes; the unit of the values follows in brackets
CURVE_X = "Interest rate per year (%)"
CURVE_Y = "Fill price"
POINTS = "points"
