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
    "The newest transactions come first. Click a column heading to sort by that column.",
    (
        "A purchase, a sale and a transfer each take one row, although Portfolio Performance books them in two "
        "accounts. The amount includes fees and taxes."
    ),
    (
        "Every transaction has a reference. To link two transactions, click the reference of one to copy it, and "
        "paste it into the note of the other. The table then shows below the note which transaction is meant."
    ),
)

# what a reference in a note stands for: day, type, security or account, and amount of the transaction
REFERS_TO = "%s %s \u00b7 %s \u00b7 %s"
REFERS_TO_SEVERAL = "%s fits %d transactions"  # the reference, how many
REFERS_TO_NOTHING = "%s: there is no such transaction"  # the reference
