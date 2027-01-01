"""Every text of the page.

The other modules of this folder contain no text of their own, so this is the
one file to change for another wording or another language.
"""

TITLE = "Rental Property"

# a figure that cannot be calculated
MISSING = "\u2013"

INTRODUCTION = (
    (
        "A property that you buy with a loan, rent out, and sell when the fixed interest period ends. Enter your "
        "figures on the left. Every figure and chart on the right follows while you type."
    ),
    (
        "Nothing of the open file is used except its currency. Your entries are saved for the next time. The "
        "figures are estimates and not advice; the tax rules are those of Germany."
    ),
)

NOT_KEPT = "Portfolio Performance could not save your entries."
NO_RESULT = (
    "Nothing can be calculated from these entries. A field marked in red cannot be read or is outside its limits, "
    "and the land value and the building value together must be above zero."
)
EQUITY_ABOVE_COST = (
    "The equity is higher than the total cost. No loan is needed, and only the total cost counts as equity."
)
SALE_TAXED = (
    "The property is sold after no more than ten years. In Germany the gain of such a sale is taxed at your marginal "
    "tax rate: the sale price less the total cost, plus the depreciation of all years. After exactly ten years, a sale "
    "one day later is free of this tax."
)

# ------------------------------------------------------------------- entries

SECTION_PURCHASE = "Purchase"
YEAR = "Year of purchase"
LAND = "Land value"
LAND_HINT = "The part of the purchase price that is paid for the land."
BUILDING = "Building value"
BUILDING_HINT = "The part that is paid for the building. Only this part is depreciated."
TRANSFER_TAX = "Real estate transfer tax (%)"
NOTARY = "Notary and land register (%)"
AGENT = "Agent's fee (%)"
AGENT_HINT = "All three in percent of the purchase price."
EQUITY = "Equity"
EQUITY_HINT = "What you pay yourself. The rest is borrowed."

SECTION_RENT = "Rent and upkeep"
AREA = "Living area (m\u00b2)"
RENT = "Rent per m\u00b2 and month"
RENT_HINT = "Without the service charges that the tenant pays."
UPKEEP = "Upkeep per year (%)"
UPKEEP_HINT = "Repairs and other costs that the tenant does not pay, in percent of the purchase price."

SECTION_TAXES = "Taxes"
DEPRECIATION = "Depreciation per year (%)"
DEPRECIATION_HINT = (
    "Of the building value and its share of the purchase costs. In Germany 2 % for most buildings, 3 % for one "
    "completed in 2023 or later, 2.5 % for one built before 1925."
)
TAX_RATE = "Marginal tax rate (%)"
TAX_RATE_HINT = "The tax on each further unit of your income."
LOSS = "A loss lowers other taxes"
LOSS_HINT = "In Germany a loss from renting is set off against your other income of the same year."
YES = "Yes"
NO = "No"

SECTION_LOAN = "Loan"
RATE = "Borrowing rate per year (%)"
REPAYMENT = "Initial repayment per year (%)"
REPAYMENT_HINT = "Interest and repayment together are the payment. It stays the same until the loan is paid back."
YEARS = "Fixed interest period (years)"
YEARS_HINT = "The property is sold at its end, and the rest of the loan is paid back."
PAYMENTS = "Payments"
PAYMENTS_HINT = "How often interest is calculated and a payment is made. Banks do both every month."
MONTHLY = "Monthly"
YEARLY = "Yearly"

SECTION_CHANGES = "Changes per year"
RENT_CHANGE = "Rent (%)"
UPKEEP_CHANGE = "Upkeep (%)"
VALUE_CHANGE = "Property value (%)"
VALUE_CHANGE_HINT = "From one year to the next. A figure below zero is a fall."

# ------------------------------------------------------------------- results

TILE_GAIN = "Gain"
TILE_RETURN = "Return on equity per year"
TILE_CASH_FLOW = "Cash flow per month, first year"
TILE_PAYMENT = "Loan payment per month"

TAB_SUMMARY = "Summary"
TAB_VALUE = "Property"
TAB_LOAN = "Loan"
TAB_FLOWS = "Income and Expenses"
TAB_CASH_FLOW = "Cash Flow"
TAB_YEARS = "Year by Year"

# the summary: a heading and its lines
SUMMARY_PURCHASE = "Purchase"
PRICE = "Purchase price"
PURCHASE_COSTS = "Purchase costs"
TOTAL_COST = "Total cost"
EQUITY_SHARE = "Equity, in percent of the purchase price"
LOAN = "Loan"
LOAN_SHARE = "Loan, in percent of the purchase price"

SUMMARY_LOAN = "Loan"
PAYMENT_PER_MONTH = "Payment per month"
PAYMENT_PER_YEAR = "Payment per year"
REMAINING_DEBT = "Remaining debt at the end"
REMAINING_SHARE = "Remaining debt, in percent of the purchase price"

SUMMARY_FIRST_YEAR = "First year"
RENT_OF_YEAR = "Rent"
UPKEEP_OF_YEAR = "Upkeep"
DEPRECIATION_OF_YEAR = "Depreciation"
GROSS_YIELD = "Gross rental yield"
NET_YIELD = "Net rental yield"
PRICE_TO_RENT = "Purchase price in yearly rents"
YIELDS = (
    "Gross rental yield: the rent of a year divided by the purchase price. Net rental yield: the rent less the "
    "upkeep, divided by the total cost."
)

SUMMARY_SALE = "Sale"
SALE_PRICE = "Sale price"
VALUE_RISE = "Change in value"
SALE_TAX = "Tax on the sale"
PAYOUT = "Paid out to you"

SUMMARY_RESULT = "Result"
CASH_FLOWS = "Cash flow of all years"
GAIN = "Gain"
GAIN_PER_YEAR = "Gain per year"
GAIN_PER_MONTH = "Gain per month"
RETURN = "Return on equity per year"
RESULT = (
    "Gain: what is paid out to you at the sale, plus the cash flow of all years, less your equity.",
    (
        "Return on equity per year: the internal rate of return. At this yearly interest rate your equity today, "
        "the cash flow at the end of each year and the payout at the sale balance out."
    ),
)

# ---------------------------------------------------------------- the charts

# along the axes; the unit of the values follows in brackets
AMOUNT = "Amount"
YEAR_AXIS = "Year"

VALUE_TITLE = "Property value and remaining debt"
VALUE_X = "Start of the year"
VALUE_SERIES = "Property value"
DEBT_SERIES = "Remaining debt"
VALUE_INTRODUCTION = (
    "The value of the property and the debt at the start of each year. The last point is the sale. The distance "
    "between the two lines is the part of the property that is yours."
)

LOAN_TITLE = "Loan payments per year"
INTEREST = "Interest"
REPAYMENT_SERIES = "Repayment"
LOAN_INTRODUCTION = (
    "Each bar is the payment of one year. The debt gets smaller, so the interest takes less of the payment and the "
    "repayment more."
)

FLOWS_TITLE = "Income and expenses per year"
RENT_SERIES = "Rent"
PAYMENT_SERIES = "Loan payment"
UPKEEP_SERIES = "Upkeep"
TAX_SERIES = "Tax"
FLOWS_INTRODUCTION = (
    "The rent is the income. The loan payment, the upkeep and the tax are the expenses. A tax below zero is money "
    "back: a loss from renting lowers your other taxes."
)

CASH_FLOW_TITLE = "Cash flow per year"
CASH_FLOW = "Cash flow"
CASH_FLOW_INTRODUCTION = (
    "What is left of the rent of a year after upkeep, loan payment and tax. Below zero, you pay the difference "
    "from your other income."
)

# ----------------------------------------------------------------- the table

# %s: the currency
YEARS_INTRODUCTION = "All amounts in %s. The property value and the debt are those at the start of the year."
COLUMN_YEAR = "Year"
COLUMN_VALUE = "Property value"
COLUMN_DEBT = "Debt"
COLUMN_TAXABLE = "Taxable result"
ALL_YEARS = "All years"
