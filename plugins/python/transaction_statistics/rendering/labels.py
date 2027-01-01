"""Every text of the page.

The other modules of this folder contain no text of their own, so this is the
one file to change for another wording or another language. In the texts for
``page.js``, what is in braces is filled in there.
"""

from calculating import Group

TITLE = "Statistics"

NO_TRANSACTIONS = "The file has no transactions with money, so there is nothing to show."
NOT_COUNTED = "Not counted, because Portfolio Performance has no exchange rate for them: amounts in %s."

# the choices above the figures
SHOWN = "Show"
ACCOUNT = "Account"
ALL_ACCOUNTS = "All accounts"

# what can be looked at: its name, the groups that belong to it, and what it stands for; at first
# the first one that the file has bookings of
VIEWS = (
    ("Withdrawals", (Group.WITHDRAWALS,), "Money taken out of your cash accounts."),
    ("Deposits", (Group.DEPOSITS,), "Money paid into your cash accounts."),
    (
        "Deposits and withdrawals",
        (Group.DEPOSITS, Group.WITHDRAWALS),
        "All money that came into your portfolio from outside or left it. Transfers between your own accounts are not "
        "counted.",
    ),
    ("Purchases", (Group.PURCHASES,), "Money spent on securities, with fees and taxes."),
    ("Sales", (Group.SALES,), "Money received for securities, after fees and taxes."),
    ("Dividends", (Group.DIVIDENDS,), "Dividends as they were paid out, after taxes."),
    ("Interest", (Group.INTEREST,), "Interest received, after taxes, and interest charged."),
    (
        "Fees",
        (Group.FEES,),
        "Fees and refunds of fees, also the fees that are part of a purchase, a sale or another transaction.",
    ),
    (
        "Taxes",
        (Group.TAXES,),
        "Taxes and tax refunds, also the taxes that are part of a sale, a dividend or another transaction.",
    ),
    (
        "Deliveries",
        (Group.DELIVERIES,),
        "Securities that were delivered into your securities accounts or out of them, with the value they were booked "
        "with. No money was moved.",
    ),
)

# above the tabs
COUNT = "Bookings"
TOTAL = "Total"
MEDIAN = "Median"
AVERAGE = "Average"
LARGEST = "Largest"

TAB_TIME = "Over Time"
TAB_HISTOGRAM = "Histogram"
TAB_LARGEST = "Largest"
TAB_RHYTHM = "Rhythm"
TAB_CALENDAR = "Calendar"

AMOUNT = "Amount"
BOOKINGS = "Number of bookings"

LENGTH = "One bar for each"
LENGTHS = (("month", "Month"), ("quarter", "Quarter"), ("year", "Year"))
PER_PERIOD = "In and out"
IN = "In"
OUT = "Out"
TIME = "Time"
RUNNING_TOTAL = "Total since the start of the period"
CUT = "Only the last %d bars are shown. Please check whether the date of the first transaction is right."

SIZES = "How large the bookings are"
SIZES_REMARK = (
    "Each bar counts the bookings of a range of amounts. An amount at the limit of two ranges belongs to the upper "
    "one. If some amounts are far larger than the others, the ranges get wider from bar to bar. "
    "Half of all bookings are below the median and half are above it. Unlike the average, it does not change much "
    "because of a few very large bookings."
)

MEASURE = "Bars show"
MEASURES = (("count", "Number"), ("amount", "Amount"))
BY_MONTH = "Month of the year"
BY_DAY = "Day of the month"
BY_WEEKDAY = "Day of the week"
PAUSES = "Days from one booking to the next"
PAUSES_REMARK = "Several bookings on one day count as one here. The bars always show a number."
DAYS = "Days"

CALENDAR_REMARK = (
    "What came in and went out in each month, added up. Blue is money that came in, orange money that went out. The "
    "stronger the color, the more money. Years without a booking are left out."
)
YEAR = "Year"

LARGEST_REMARK = (
    "The %d largest bookings. Click a reference to copy it, and paste it into Fuzzy Search to see all about "
    "the transaction."
)
DATE = "Date"
TYPE = "Type"
SECURITY = "Security"
REFERENCE = "Reference"

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")

# for page.js
TEXTS = {
    "backwards": "The period ends before it begins.",
    "nothing": "There is no such booking in this period and account.",
    "month": "{month} {year}",
    "quarter": "Q{number} {year}",
    "range": "{from} to {to}",
}
