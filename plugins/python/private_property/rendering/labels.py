"""Every text of the page.

The other modules of this folder contain no text of their own, so this is the
one file to change for another wording or another language.
"""

TITLE = "Private Property"

# a figure that cannot be calculated
MISSING = "\u2013"

INTRODUCTION = (
    (
        "How expensive a property to live in should be at most, if you want to be free of debt after the years you "
        "enter. Three rules of thumb each give a highest price, and the lowest of them counts. Enter your figures on "
        "the left. Every figure and chart on the right follows while you type."
    ),
    (
        "Nothing of the open file is used except its currency. Your entries are saved for the next time. The "
        "figures are estimates and not advice: a bank looks at more than these figures."
    ),
)

NOT_KEPT = "Portfolio Performance could not save your entries."
NO_RESULT = (
    "No purchase price follows from these entries. Either a field marked in red cannot be read or is outside its "
    "limits, or you have no equity: it should pay at least the purchase costs."
)
# the rule that sets the highest purchase price
LIMIT_BUDGET = "Your budget sets the limit: a higher payment would be more than what is left of your income."
LIMIT_INCOME = (
    "Your income sets the limit: more would be left each month, but the payment should not take more than 35 % of "
    "your net income."
)
LIMIT_EQUITY = (
    "Your equity sets the limit: you could pay back a larger loan, but your equity should pay at least the purchase "
    "costs."
)
NOTHING_LEFT = "Nothing is left of your income for a loan. Only your equity pays for the property."

# ------------------------------------------------------------------- entries

SECTION_MONTH = "Each month"
INCOME = "Net income"
INCOME_HINT = "Of everyone who pays for the property, after taxes."
LIVING = "Living costs"
LIVING_HINT = "Everything but housing: food, car, insurance, savings."
RUNNING = "Running costs of the property"
RUNNING_HINT = "Heating, water, charges and repairs."

SECTION_PURCHASE = "Equity and purchase costs"
EQUITY = "Equity"
EQUITY_HINT = "What you pay yourself."
TRANSFER_TAX = "Real estate transfer tax (%)"
NOTARY = "Notary and land register (%)"
AGENT = "Agent's fee (%)"
AGENT_HINT = "All three in percent of the purchase price."

SECTION_LOAN = "Loan"
DEBT_FREE = "Free of debt after (years)"
DEBT_FREE_HINT = "The last payment. The fewer years, the smaller the loan and the cheaper the house."
RATE = "Borrowing rate per year (%)"
YEARS = "Fixed interest period (years)"
LATER_RATE = "Borrowing rate afterwards (%)"
LATER_RATE_HINT = (
    "After the fixed interest period, if the loan is not paid back by then. The payment stays the same all the "
    "time, so a higher rate here makes the loan smaller."
)

# ------------------------------------------------------------------- results

TILE_PRICE = "Highest purchase price"
TILE_LOAN = "Loan"
TILE_PAYMENT = "Payment per month"
TILE_SHARE = "Share of the net income"
TILE_DEBT_FREE = "Free of debt after"

TAB_SUMMARY = "Summary"
TAB_PURCHASE = "Purchase"
TAB_PAYMENTS = "Monthly Payments"
TAB_LOAN = "Loan"
TAB_YEARS = "Year by Year"

# the summary: a heading and its lines
SUMMARY_RULES = "Highest price by each rule"
RULE_BUDGET = "Budget: payment at most what is left each month"
RULE_INCOME = "Income: payment at most 35 % of the net income"
RULE_EQUITY = "Equity: it pays at least the purchase costs"

SUMMARY_MONTH = "Each month"
LEFT = "Left after these costs"
PAYMENT = "Payment for the loan"
SHARE_OF_INCOME = "Payment, in percent of the net income"
NOT_SPENT = "Left after the payment"

SUMMARY_PURCHASE = "What you can pay"
LOAN = "Loan"
BUDGET = "Loan and equity"
PURCHASE_COSTS = "Purchase costs"
PRICE = "Highest purchase price"
EQUITY_SHARE = "Equity, in percent of the purchase price"
LOAN_SHARE = "Loan, in percent of the purchase price"

SUMMARY_COSTS = "Purchase costs"
TRANSFER_TAX_AMOUNT = "Real estate transfer tax"
NOTARY_AMOUNT = "Notary and land register"
AGENT_AMOUNT = "Agent's fee"
ALL_COSTS = "All purchase costs"

SUMMARY_LOAN = "Loan"
FIRST_INTEREST = "Interest in the first payment"
FIRST_REPAYMENT = "Repayment in the first payment"
REPAYMENT_RATE = "Initial repayment per year, in percent of the loan"
REMAINING_DEBT = "Remaining debt after the fixed interest period"
REMAINING_SHARE = "Remaining debt, in percent of the loan"
INTEREST_WHILE_FIXED = "Interest in the fixed interest period"
INTEREST_OF_ALL_YEARS = "Interest until the loan is paid back"
# behind a number of years
YEARS_UNIT = "years"

# ---------------------------------------------------------------- the charts

# along the axes; the unit of the values follows in brackets
AMOUNT = "Amount"

INTEREST = "Interest"
REPAYMENT_SERIES = "Repayment"

PURCHASE_TITLE = "Where the money comes from, and what it pays for"
MONEY_FROM = "Where the money comes from"
MONEY_FOR = "What it pays for"
PURCHASE_PRICE = "Purchase price"
PURCHASE_INTRODUCTION = (
    "Both bars are equally high: the loan and the equity pay the purchase price and the purchase costs."
)

PAYMENTS_TITLE = "What the monthly payment is made of"
PAYMENTS_X = "Year of the loan"
PAYMENTS_Y = "Per month"
PAYMENTS_INTRODUCTION = (
    "The payment is the same every month until you are free of debt. Each bar is a month of one year, on average: the "
    "debt gets smaller, so less of the payment is interest and more of it pays back the loan. The interest can jump "
    "up once, when the borrowing rate changes after the fixed interest period."
)

LOAN_TITLE = "The loan over the years"
LOAN_X = "Years since the purchase"
DEBT_SERIES = "Remaining debt"
INTEREST_SO_FAR = "Interest paid so far"
LOAN_INTRODUCTION = (
    "The debt at the end of each year, and the interest paid up to then. The bend in the lines is the end of the "
    "fixed interest period, from where the other borrowing rate counts."
)

# ----------------------------------------------------------------- the table

# %s: the currency
YEARS_INTRODUCTION = (
    "All amounts in %s. A payment is made every month. The table ends when the loan is paid back."
)
COLUMN_YEAR = "Year"
COLUMN_RATE = "Borrowing rate"
COLUMN_DEBT = "Debt at the start"
COLUMN_REMAINING = "Debt at the end"
ALL_YEARS = "All years"
