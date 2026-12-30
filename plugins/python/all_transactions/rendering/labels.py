"""Every text of the page.

The other modules of this folder contain no text of their own, so this is the
one file to change for another wording or another language. The names and
colors of the types, the names of the columns and those of the lines in the
details are those of the shared ``render.transaction_cells``.
"""

TITLE = "All Transactions"

NO_TRANSACTIONS = "The file has no transactions."

# names of the tabs
TAB_TIMELINE = "Timeline"
TAB_TABLE = "Table"

# tiles above the timeline
TRANSACTIONS = "Transactions"
FIRST = "First"
LAST = "Last"

# in the details of a transaction on the timeline, below its note
DETAIL_REFERS_TO = "Refers to"

# above the table
TABLE_INTRODUCTION = (
    "Latest first; a click on the heading of a column sorts by it. A purchase, a sale and a transfer are one "
    "row each, although Portfolio Performance books them in two accounts. Fees and taxes are part of the amount. "
    "The reference stands for the transaction: click it to copy it, and paste it into the note of another one. "
    "Below that note the table then says which transaction is meant."
)

# what a reference in a note stands for: day, type, security or account, and amount of the transaction
REFERS_TO = "%s %s \u00b7 %s \u00b7 %s"
REFERS_TO_SEVERAL = "%s fits %d transactions"  # the reference, how many
REFERS_TO_NOTHING = "%s: there is no such transaction"  # the reference
