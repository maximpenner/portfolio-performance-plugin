"""Every text of the page.

The other modules of this folder contain no text of their own, so this is the
one file to change for another wording or another language. The names of the
types, of the columns that every list of transactions has and of the fields of
a transaction are those of the shared ``render.transaction_cells``.
"""

from render import transaction_cells as cells

from calculating import Field

TITLE = "Changes since Start"

NOT_KEPT = (
    "There is nothing to compare: Portfolio Performance could not say what the file contained when it was opened."
)

INTRODUCTION = "All transactions that were added, deleted or changed since you opened the file on %s."
STARTS_OVER = "Saving the file does not clear this list. Closing and opening the file does."

NOTHING_CHANGED = "No transaction was added, deleted or changed."

# tiles at the top, and the headings of the lists
NEW = "New"
DELETED = "Deleted"
CHANGED = "Changed"

# columns that only this plugin has
COLUMN_FIELD = "What"
COLUMN_BEFORE = "Before"
COLUMN_NOW = "Now"

FIELDS = {
    Field.KIND: cells.TYPE,
    Field.DATE: cells.DATE,
    Field.SECURITY: cells.SECURITY,
    Field.SHARES: cells.SHARES,
    Field.AMOUNT: cells.AMOUNT,
    Field.TARGET_AMOUNT: cells.TARGET_AMOUNT,
    Field.FEES: cells.FEES,
    Field.TAXES: cells.TAXES,
    Field.GROSS_VALUE: "Gross value",
    Field.PORTFOLIO: cells.PORTFOLIO,
    Field.TARGET_PORTFOLIO: cells.TARGET_PORTFOLIO,
    Field.ACCOUNT: cells.ACCOUNT,
    Field.TARGET_ACCOUNT: cells.TARGET_ACCOUNT,
    Field.EX_DATE: cells.EX_DATE,
    Field.NOTE: cells.NOTE,
    Field.SOURCE: cells.SOURCE,
}

# in place of a value the transaction does not have
NO_VALUE = "none"

# a part of the amount that was booked in another currency: the amount, the original amount, the exchange rate
CONVERTED = "%s (%s at %s)"
