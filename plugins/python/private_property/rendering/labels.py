"""Every text of the page.

The other modules of this folder contain no text of their own, so this is the
one file to change for another wording or another language.
"""

TITLE = "Private Property"

# a figure that cannot be calculated
MISSING = "\u2013"

INTRODUCTION = (
    (
        "How expensive a property to live in may be. What is left of your income each month pays a loan, and the "
        "loan and your equity pay the purchase price and the costs of the purchase. Enter your figures on the "
        "left. Every figure and chart on the right follows while you type."
    ),
    (
        "Nothing of the open file is used except its currency. Your entries are saved for the next time. The "
        "figures are estimates and not advice: a bank looks at more than these figures."
    ),
)

NOT_KEPT = "Portfolio Performance could not save your entries."
NO_RESULT = (
    "Nothing can be calculated from these entries. A field marked in red cannot be read or is outside its limits. "
    "The borrowing rate and the initial repayment must not both be zero, and either something must be left of "
    "your income or you must have equity."
)
NOTHING_LEFT = "Nothing is left of your income for a loan. Only your equity pays for the property."
LARGE_SHARE = (
    "The payment for the loan takes more than 35 % of your net income. A common rule is to stay below that, so "
    "that enough is left for everything else."
)
EQUITY_BELOW_COSTS = (
    "Your equity is lower than the purchase costs. Banks usually expect you to pay at least these costs yourself."
)
NOT_PAID_BACK = (
    "The loan is never paid back: after the fixed interest period the payment does not cover more than the "
    "interest. The table of the years ends where the debt stops falling."
)

# ------------------------------------------------------------------- entries

SECTION_MONTH = "Each month"
INCOME = "Net income"
INCOME_HINT = "Of everyone who pays for the property, after taxes."
LIVING = "Living costs"
LIVING_HINT = "Everything but housing: food, car, insurance, savings."
RUNNING = "Running costs of the property"
RUNNING_HINT = "Heating, water, charges and repairs. What is left after both goes to the bank."

SECTION_PURCHASE = "Equity and purchase costs"
EQUITY = "Equity"
EQUITY_HINT = "What you pay yourself."
TRANSFER_TAX = "Real estate transfer tax (%)"
NOTARY = "Notary and land register (%)"
AGENT = "Agent's fee (%)"
AGENT_HINT = "All three in percent of the purchase price."

SECTION_LOAN = "Loan"
RATE = "Borrowing rate per year (%)"
REPAYMENT = "Initial repayment per year (%)"
REPAYMENT_HINT = "Interest and repayment together are the payment. It stays the same until the loan is paid back."
YEARS = "Fixed interest period (years)"
LATER_RATE = "Borrowing rate afterwards (%)"
LATER_RATE_HINT = (
    "After the fixed interest period. The payment stays the same, so a higher rate makes the loan last longer."
)

# ------------------------------------------------------------------- results

TILE_PRICE = "Highest purchase price"
TILE_LOAN = "Loan"
TILE_PAYMENT = "Payment per month"
TILE_SHARE = "Share of the net income"
TILE_PAID_BACK = "Paid back after"

TAB_SUMMARY = "Summary"
TAB_MONTH = "Monthly Budget"
TAB_PURCHASE = "Purchase"
TAB_LOAN = "Loan"
TAB_RATES = "Borrowing Rate"
TAB_YEARS = "Year by Year"

# the summary: a heading and its lines
SUMMARY_MONTH = "Each month"
LEFT_FOR_LOAN = "Left for the loan"
SHARE_OF_INCOME = "Left for the loan, in percent of the net income"

SUMMARY_PURCHASE = "What you can pay"
LOAN = "Loan"
BUDGET = "Loan and equity"
PURCHASE_COSTS = "Purchase costs"
PRICE = "Highest purchase price"
EQUITY_SHARE = "Equity, in percent of the purchase price"
LOAN_SHARE = "Loan, in percent of the purchase price"

# the rule, at the top of the summary
RULE_TITLE = "How the highest purchase price is calculated"
RULE_INTRODUCTION = (
    "The rule: what is left of your net income each month, after your living costs and the running costs of the "
    "property, is what you can pay the bank. The loan is as large as this payment allows. The loan and your equity "
    "pay the purchase price and the purchase costs."
)
# each step: its name, the rule in words, and the rule with the figures of the page, each named in braces
STEP_PAYMENT = "1. Payment per month"
STEP_PAYMENT_RULE = "Net income \u2212 living costs \u2212 running costs"
STEP_PAYMENT_FIGURES = "{income} \u2212 {living} \u2212 {running}"
STEP_LOAN = "2. Loan"
STEP_LOAN_RULE = "Payment per month \u00d7 12 \u00f7 (borrowing rate + initial repayment)"
STEP_LOAN_FIGURES = "{paymentPerYear} \u00f7 {loanRate}"
STEP_PRICE = "3. Highest purchase price"
STEP_PRICE_RULE = "(Loan + equity) \u00f7 (1 + purchase costs in percent)"
STEP_PRICE_FIGURES = "({loan} + {equity}) \u00f7 (1 + {costsRate})"
IS = " = "
RULE_CHECKS = (
    "Two common rules of thumb are checked as well, and the page warns if one is not kept: the payment should not "
    "be more than 35 % of your net income (yours: {paymentShare}), and your equity should at least pay the "
    "purchase costs ({equity} against {purchaseCosts})."
)

SUMMARY_COSTS = "Purchase costs"
TRANSFER_TAX_AMOUNT = "Real estate transfer tax"
NOTARY_AMOUNT = "Notary and land register"
AGENT_AMOUNT = "Agent's fee"
ALL_COSTS = "All purchase costs"

SUMMARY_LOAN = "Loan"
FIRST_INTEREST = "Interest in the first payment"
FIRST_REPAYMENT = "Repayment in the first payment"
REMAINING_DEBT = "Remaining debt after the fixed interest period"
REMAINING_SHARE = "Remaining debt, in percent of the loan"
INTEREST_WHILE_FIXED = "Interest in the fixed interest period"
PAID_BACK_AFTER = "Paid back after"
INTEREST_OF_ALL_YEARS = "Interest until the loan is paid back"
# behind a number of years
YEARS_UNIT = "years"

# ---------------------------------------------------------------- the charts

# along the axes; the unit of the values follows in brackets
AMOUNT = "Amount"

MONTH_TITLE = "Where the net income of a month goes"
INTEREST = "Interest"
REPAYMENT_SERIES = "Repayment"
MONTH_INTRODUCTION = (
    "Interest and repayment together are the first payment to the bank. With every payment the interest takes a "
    "little less of it and the repayment a little more."
)

PURCHASE_TITLE = "Where the money comes from, and what it pays for"
MONEY_FROM = "Where the money comes from"
MONEY_FOR = "What it pays for"
PURCHASE_PRICE = "Purchase price"
PURCHASE_INTRODUCTION = (
    "Both bars are equally high: the loan and the equity pay the purchase price and the purchase costs."
)
MONTH_SERIES = "Per month"

LOAN_TITLE = "The loan over the years"
LOAN_X = "Years since the purchase"
DEBT_SERIES = "Remaining debt"
INTEREST_SO_FAR = "Interest paid so far"
LOAN_INTRODUCTION = (
    "The debt at the end of each year, and the interest paid up to then. The bend in the lines is the end of the "
    "fixed interest period, from where the other borrowing rate counts."
)

RATES_TITLE = "Highest purchase price for a borrowing rate"
RATES_X = "Borrowing rate per year (%)"
RATES_Y = "Highest purchase price"
RATES_SERIES = "Purchase price for this rate"
RATES_ENTERED = "Purchase price for the rate entered"
RATES_INTRODUCTION = (
    "The highest purchase price for other borrowing rates, everything else as you entered it. The two lines cross "
    "at the rate you entered."
)

# ----------------------------------------------------------------- the table

# %s: the currency
YEARS_INTRODUCTION = (
    "All amounts in %s. A payment is made every month. The table ends when the loan is paid back, after 60 years "
    "at the latest."
)
COLUMN_YEAR = "Year"
COLUMN_RATE = "Borrowing rate"
COLUMN_DEBT = "Debt at the start"
COLUMN_REMAINING = "Debt at the end"
ALL_YEARS = "All years"
