"""Every text of the page.

The other modules of this folder contain no text of their own, so this is the
one file to change for another wording or another language. In the texts for
``page.js``, what is in braces is filled in there.
"""

TITLE = "Sankey over Time"

NO_HOLDINGS = "The file has no purchases or deliveries of securities, so there is nothing to show."
LEFT_OUT = (
    "The first transaction is from the year %d. Only the last %d years are shown. Please check whether its date "
    "is right."
)
NOT_COUNTED = "Not shown, because Portfolio Performance has no exchange rate for them: %s."
SHORT = (
    "More shares were sold or moved than were there: %s. What is shown for them can be wrong. The plugin Sanity Check "
    "says where."
)

TODAY = "Today"

# the choices above the diagram
MEASURE = "Blocks show"
MEASURE_HINT = "the height of the blocks and bands"
MEASURES = (("value", "Value on the day"), ("paid", "Amount paid"))
COLORS = "Colors by"
COLORS_HINT = "what has the same color"
COLOR_CHOICES = (("security", "Security"), ("account", "Securities account"))
LIMIT = "Combine below"
LIMIT_HINT = "securities that were always a smaller part of everything are shown together as Other"
NO_LIMIT = "nothing"
# in percent; the first one is for nothing at all
LIMITS = (0, 1, 2, 3, 5, 10)
STANDARD_LIMIT = 2
# to check
KEEP_ROOM = "Keep space of accounts"
KEEP_ROOM_HINT = "the space an account no longer needs stays empty, and no other account moves into it"
LINES = "Lines between accounts"
LINES_HINT = "separates the accounts from each other"
FEWEST_TURNS = "Minimize turns"
FEWEST_TURNS_HINT = "sorts accounts and securities so that the bands go up and down as little as possible"

EXPLANATION = (
    (
        "Each column is the last day of a year, and the last one is today. A block is one security in one securities "
        "account. A band shows where its shares went until the next column: it gets wider or narrower as their value "
        "changes."
    ),
    (
        "A band that fades in stands for shares that were bought or delivered, one that fades out for shares that were "
        "sold or delivered to somewhere else. The shares that came first also leave first."
    ),
)

# for page.js
TEXTS = {
    "other": "Other",
    "otherColors": "All others",
    "account": "Securities account",
    "from": "From",
    "to": "To",
    "securities": "Securities",
    "more": "and {count} more",
    "shares": "Shares",
    "price": "Price per share",
    "value": "Value",
    "valueOn": "Value on {day}",
    "change": "Change in value",
    "paid": "Amount paid",
    "gain": "Value above the amount paid",
    "came": "Bought",
    "cameDelivered": "Bought or delivered",
    "left": "Sold",
    "leftDelivered": "Sold or delivered",
    "moved": "{from} to {to}",
    "since": "{security}, from {before} to {after}",
    "until": "{security}, up to {after}",
}

# replaces texts of the element
DIAGRAM_LABELS = {"group": "Securities account", "name": "Security"}

PASSED = "Bought and sold between two columns"
PASSED_INTRODUCTION = "These shares were there at the end of no year, so the diagram does not show them."
PASSED_NONE = "There are no such shares."
PERIOD = "Year"
SECURITY = "Security"
ACCOUNT = "Securities account"
SHARES = "Shares"
PAID = "Amount paid"
RECEIVED = "Amount received"
RESULT = "Difference"
