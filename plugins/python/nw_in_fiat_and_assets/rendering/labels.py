"""Every text of the page."""

TITLE = "NW in Fiat and Assets"

INTRODUCTION = (
    "The chart shows your net worth at the end of each day: all cash accounts, plus all securities at their price "
    "on that day."
)
AXES = (
    "The left axis shows it in %s. The right axis shows how many units of the chosen asset you could have bought "
    "with it on that day."
)
NOT_KEPT = "Portfolio Performance could not save your choice."

# ------------------------------------------------------------------- asset

ASSET = "Asset"
NO_ASSET = "No security in the file has a price between the first and the last transaction."
PRICES = "There are prices from %s to %s. The line only covers this time."
START_AT_ZERO = "Start both y-axes at 0"
START_AT_ZERO_HINT = "Otherwise, each axis only shows the range of its line."
WITHOUT_PRICE = "Securities that cannot be chosen"
WITHOUT_PRICE_REASON = (
    "They have no price between the first and the last transaction, or there is no exchange rate for their currency."
)

# ------------------------------------------------------------------- chart

CHART_TITLE = "Net worth from %s to %s"
DAY = "Day"
NET_WORTH = "Net worth"
NET_WORTH_IN_UNITS = "Net worth in units of the asset"
IN_CURRENCY = "In %s (left axis)"
IN_ASSET = "In %s (right axis)"
