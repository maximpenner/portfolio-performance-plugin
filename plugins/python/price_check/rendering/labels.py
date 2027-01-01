"""Every text of the page.

The other modules of this folder contain no text of their own, so this is the
one file to change for another wording or another language.
"""

from calculating import LONG_GAP_DAYS, MOST_GAPS

TITLE = "Price Check"

NO_SECURITIES = "The file has no securities."

TAB_OVERVIEW = "Overview"
TAB_MISSING = "Missing Prices"
TAB_YEARS = "Prices per Year"
TAB_GAPS = "Long Gaps"

# tiles at the top of the overview
SECURITIES = "Securities"
PRICES = "Prices"
WITH_MISSING_PRICES = "Securities with missing prices"

OVERVIEW_INTRODUCTION = (
    (
        "One line for every security in the file, no matter what is selected in Portfolio Performance. A price is "
        "a day with a historical price. The price that Portfolio Performance fetched last counts as well."
    ),
    (
        "A gap is the time from one price to the next: 3 days over a weekend, a few more over public holidays. A "
        "gap of more than %d days is a long gap." % LONG_GAP_DAYS
    ),
    "The tab %s lists the securities with missing prices." % TAB_MISSING,
)

# columns of the overview
SECURITY = "Security"
SHARES = "Shares held"
# also a column of the prices per year
AVERAGE_PER_YEAR = "Average per year"
FIRST_PRICE = "First price"
LAST_PRICE = "Last price"
DAYS_SINCE_LAST_PRICE = "Days since last price"
LARGEST_GAP = "Largest gap (days)"
GAP_FROM = "Gap from"
GAP_TO = "Gap to"
LONG_GAPS = "Long gaps"

# the tab of the missing prices
MISSING_INTRODUCTION = (
    "Prices are missing if a security has none, or if you held shares more than %d days before the first price, in "
    "a long gap, or more than %d days after the last price. Only securities with missing prices are listed."
    % (LONG_GAP_DAYS, LONG_GAP_DAYS)
)
NOTHING_MISSING = "No prices are missing: every security has prices for the time you held shares of it."
WHAT_IS_MISSING = "What is missing"

# column "What is missing"; %s is filled in the order given in the comment
NO_PRICES = "No prices."
NO_PRICES_WITH_SHARES = "No prices, although you held shares."
# the day the first shares came, the day of the first price
MISSING_AT_THE_START = "You held shares from %s, but the first price is from %s."
# how many long gaps have shares
MISSING_IN_BETWEEN = "Long gaps while you held shares: %s."
# the day of the last price
MISSING_AT_THE_END_HELD = "You hold shares, but the last price is from %s."
# the day the last shares left, the day of the last price
MISSING_AT_THE_END_SOLD = "You held shares until %s, but the last price is from %s."

YEARS_INTRODUCTION = (
    (
        "The number of prices that each security has in each year, the latest year first. A year of about 250 "
        "prices has one for every trading day."
    ),
    (
        "The average per year is counted from the first price to the last: a price on every trading day gives "
        "about 250, one price a week 52 and one price a month 12."
    ),
    "A red 0 marks a year that has no price, although you held shares on more than %d of its days." % LONG_GAP_DAYS,
)
NO_YEARS = "No security has a price."

# columns of the prices per year; the years follow
ALL_YEARS = "All years"

GAPS_INTRODUCTION = (
    (
        "Every gap of more than %d days between two prices, the longest first. A security with more than %d "
        "long gaps is listed with its %d longest." % (LONG_GAP_DAYS, MOST_GAPS, MOST_GAPS)
    ),
    (
        "A gap runs from the day of one price to the day of the next. On the days in between, Portfolio "
        "Performance values the security at the price before the gap."
    ),
)
NO_LONG_GAPS = "No security has a gap of more than %d days between two prices." % LONG_GAP_DAYS

# columns of the long gaps
PRICE_BEFORE = "Price before"
NEXT_PRICE = "Next price"
GAP_DAYS = "Days"
SHARES_IN_GAP = "Shares held in the gap"
YES = "Yes"
NO = "No"
