"""Every text of the page.

The other modules of this folder contain no text of their own, so this is the
one file to change for another wording or another language.
"""

TITLE = "Saving Sensitivity"

# a figure that cannot be calculated
MISSING = "\u2013"

INTRODUCTION = (
    (
        "What your savings grow to with compound interest, and how much the final sum changes if one of your entries "
        "is higher or lower. Enter your figures on the left. Everything on the right follows while you type."
    ),
    (
        "Nothing of the open file is used except its currency. Your entries are saved for the next time. The figures "
        "are estimates and not advice: no investment earns the same interest every year for sure."
    ),
)

NOT_KEPT = "Portfolio Performance could not save your entries."
NO_RESULT = "Nothing can be calculated: a field marked in red cannot be read or is outside its limits."

# ------------------------------------------------------------------- entries

SECTION_SAVINGS = "Savings"
INITIAL = "Initial sum"
SAVING = "Saving rate"
SAVING_HINT = "What you pay each time."
SAVING_INTERVAL = "Paid"
TIMING = "Time of payment"
TIMING_HINT = "At the start (in advance) or at the end (in arrears) of each month, quarter or year."
INCREASE = "Yearly increase (%)"
INCREASE_HINT = "By how much you raise the saving rate after each year."

SECTION_INTEREST = "Interest"
INTEREST = "Interest rate per year (%)"
INTEREST_INTERVAL = "Credited"
INTEREST_INTERVAL_HINT = "From then on the interest earns interest too. Monthly means a twelfth of the yearly rate."

SECTION_DURATION = "Duration"
YEARS = "Years"

MONTHLY = "Monthly"
QUARTERLY = "Quarterly"
YEARLY = "Yearly"
IN_ADVANCE = "In advance"
IN_ARREARS = "In arrears"

# ------------------------------------------------------------------- results

FINAL_SUM = "Final sum"
PAID_IN = "Paid in"
INTEREST_EARNED = "Interest earned"
INTEREST_SHARE = "Interest, in percent of the final sum"
TILE_SHARE = "Share of interest"
EFFECTIVE_RATE = "Effective interest per year"

GROUP_SENSITIVITY = "Sensitivity of the final sum"

TAB_SUMMARY = "Summary"
TAB_YEARS = "Year by Year"
TAB_SAVING = "Saving Rate"
TAB_INTEREST = "Interest Rate"
TAB_INITIAL = "Initial Sum"
TAB_DURATION = "Duration"
TAB_INCREASE = "Yearly Increase"
TAB_TIMING = "Timing"

# the summary: a heading and its lines
SUMMARY_PAID = "What you pay in"
PAYMENTS = "Number of payments"
LAST_SAVING = "Saving rate in the last year"
ALL_SAVINGS = "All savings"

SUMMARY_INTEREST = "Interest"
INTEREST_PER_PERIOD = "Interest each time it is credited"

SUMMARY_RESULT = "Result"

# ---------------------------------------------------------------- the charts

# along an axis whose values are amounts: what it is and the currency
WITH_CURRENCY = "%s (%s)"

# at the place of what is entered
MARK = "Your entry"

GROWTH_TITLE = "How the sum grows"
GROWTH_X = "Years"
GROWTH_Y = "Sum"
SAVINGS_SERIES = "Savings"

SAVING_TITLE = "Final sum by saving rate"
SAVING_INTRODUCTION = "From no savings to twice your saving rate."
INTEREST_TITLE = "Final sum by interest rate"
INTEREST_INTRODUCTION = "Up to 5 percentage points below and above your interest rate."
INITIAL_TITLE = "Final sum by initial sum"
INITIAL_INTRODUCTION = "From no initial sum to twice yours."
DURATION_TITLE = "Final sum by duration"
DURATION_X = "Duration (years)"
DURATION_INTRODUCTION = "Up to 10 years shorter and longer."
INCREASE_TITLE = "Final sum by yearly increase of the saving rate"
INCREASE_X = "Yearly increase of the saving rate (%)"
INCREASE_INTRODUCTION = "Up to 5 percentage points below and above your increase."

TIMING_TITLE = "Other times of payment"
TIMING_Y = "Compared with your final sum"
TIMING_INTRODUCTION = "You pay the same amount per year, in more or fewer parts, in advance or in arrears."
CREDITING_TITLE = "Interest credited more or less often"
CREDITING_INTRODUCTION = "The interest rate per year stays the same."

# ----------------------------------------------------------------- the table

# %s: the currency
YEARS_INTRODUCTION = "All amounts in %s. The initial sum is not among the savings."
COLUMN_YEAR = "Year"
COLUMN_SAVINGS = "Savings of the year"
COLUMN_INTEREST = "Interest"
COLUMN_SUM = "Sum at the end"
ALL_YEARS = "All years"
