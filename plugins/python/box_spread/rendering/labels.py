"""Every text of the page.

The other modules of this folder contain no text of their own, so this is the
one file to change for another wording or another language.
"""

TITLE = "Box Spread"

# a figure that cannot be calculated
MISSING = "\u2013"

INTRODUCTION = (
    "Selling a box spread is a way to borrow: the seller receives the price of the box now and pays "
    "back the difference of its two strikes at expiry. The difference of the two amounts is the "
    "interest. Nothing of the file open in Portfolio Performance is used; what is entered here is kept."
)
NOT_KEPT = "Portfolio Performance could not keep what is entered here."

# ---------------------------------------------------------------- conditions

CONDITIONS_HEADING = "Conditions"

UPPER_STRIKE = "Upper strike"
UPPER_STRIKE_HINT = "The higher of the two strike prices of the box, in points."
LOWER_STRIKE = "Lower strike"
LOWER_STRIKE_HINT = "The lower one. The difference of the two is paid back at expiry."
MULTIPLIER = "Multiplier"
MULTIPLIER_HINT = "What one point is worth in money."
FEES = "Fees"
FEES_HINT = "Of the whole trade, in money. They reduce what is received."
CURRENCY = "Currency"
CURRENCY_HINT = "Of the multiplier and the fees. It is only shown behind the amounts; nothing is converted."
START = "Start"
START_HINT = "The day the amount is received."
EXPIRY = "Expiry"
EXPIRY_HINT = "The day the amount is paid back."
FILL_PRICE = "Fill price"
FILL_PRICE_HINT = "The price the box is sold for, in points."
PRICE_STEP = "Price step"
PRICE_STEP_HINT = "The table below also shows one step below and one step above the fill price."

# ------------------------------------------------------------------- results

RESULT_HEADING = "Loan"
NO_RESULT = (
    "These conditions are no loan. Every field but the currency must be filled in, the upper strike must "
    "be above the lower one, the expiry after the start, and the fill price must leave an amount after fees."
)

DAYS = "Days"
PROCEEDS = "Received at the start"
FACE_VALUE = "Paid back at expiry"
INTEREST = "Interest"
RATE = "Interest rate per year"

STEPS_HEADING = "One price step down and up"
STEPS_INTRODUCTION = "A lower fill price means that less is received for the same amount paid back: a higher rate."
ONE_STEP_DOWN = "One step down"
AS_ENTERED = "As entered"
ONE_STEP_UP = "One step up"

# --------------------------------------------------------------------- chart

CURVE_TITLE = "Fill price for an interest rate"
CURVE_INTRODUCTION = (
    "The fill price that leads to each interest rate, with the other conditions as entered. Where the "
    "two lines cross is the rate of the fill price entered."
)
CURVE_SERIES = "Fill price for this rate"
CURVE_ENTERED = "Fill price entered"
# along the axes; the unit of the values follows in brackets
CURVE_X = "Interest rate per year (%)"
CURVE_Y = "Fill price"
POINTS = "points"
