"""Every text of the page."""

TITLE = "NW in Fiat and Assets"

INTRODUCTION = (
    "The net worth at the end of each day: all cash accounts, and all securities at their price of that day. "
    "The left axis shows it in %s, the right axis in units of the asset chosen here: how many of them the "
    "whole net worth would have bought on that day."
)
NOT_KEPT = "Portfolio Performance could not keep what is chosen here."

# ------------------------------------------------------------------- asset

ASSET = "Asset"
NO_ASSET = "No security of the file has a price between the first and the last transaction."
PRICES = "Prices from %s to %s. Outside of this time there is no line."
START_AT_ZERO = "Start both y-axis at 0"
START_AT_ZERO_HINT = "Otherwise each axis shows only the range of its line."
WITHOUT_PRICE = "Securities that cannot be chosen"
WITHOUT_PRICE_REASON = (
    "They have no price between the first and the last transaction, or no exchange rate is known for their currency."
)

# ------------------------------------------------------------------- chart

CHART_TITLE = "Net worth from %s to %s"
DAY = "Day"
NET_WORTH = "Net worth"
NET_WORTH_IN_UNITS = "Net worth in units of the asset"
IN_CURRENCY = "In %s (left axis)"
IN_ASSET = "In %s (right axis)"
