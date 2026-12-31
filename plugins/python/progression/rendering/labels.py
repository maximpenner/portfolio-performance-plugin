"""Every text of the page. What is in curly brackets is filled by ``page.js``."""

TITLE = "Progression"

EXPLANATION = (
    (
        "The chart shows your net worth at the end of each day: all cash accounts, plus all securities at their "
        "price on that day. Only the days of the selected period count."
    ),
    (
        "The largest drawdown is the largest fall in percent, measured from the top before it. A top before the "
        "period does not count."
    ),
    (
        "The exponential curve gains the same percentage every year. It is the curve that comes closest to your "
        "net worth, starting with the first transaction of the period."
    ),
    (
        "Deposits and withdrawals are part of your net worth: a withdrawal lowers the line like a loss, and a "
        "deposit raises it. The yearly gain of the curve is therefore not the return of your investments."
    ),
)

# instead of the chart
BACKWARDS = "The period ends before it begins."
NO_DAY = "This period contains no day."

# ------------------------------------------------------------------- chart

CHART_TITLE = "Net worth from {from} to {to}"
DAY = "Day"
NET_WORTH = "Net worth"
CURVE = "Exponential curve"

# in the chart, in one line each
IN_CHART = {
    "highest": "Highest point: {amount}",
    "lowest": "Lowest point: {amount}",
    "drawdown": "Largest drawdown: {share}",
    "recovery": "Longest until a top was reached again: {days}",
    "open": "Top not reached again for {days}",
    "curve": "Exponential curve: {gain} per year",
}

# -------------------------------------------------------------- below it

HIGHEST = "Highest point"
LOWEST = "Lowest point"
DRAWDOWN = "Largest drawdown"
RECOVERY = "Longest until a top was reached again"

BELOW = {
    "point": "{amount} on {day}",
    "drawdown": "{share} ({change}), from {before} on {from} to {after} on {to}",
    "recovery": "{days}, the top of {amount} on {from} was reached again on {to}",
    "open": "The top of {amount} on {from} was not reached again in this period, for {days}.",
    "curve": "{gain} per year, from {before} on {from} to {after} on {to}",
    "none": "None in this period",
    "noCurve": "None: it needs a transaction, some days after it, and a net worth above zero",
}

ONE_DAY = "1 day"
DAYS = "{count} days"
