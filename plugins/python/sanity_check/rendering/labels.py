"""Every text of the page.

The other modules of this folder contain no text of their own, so this is the
one file to change for another wording or another language. The names of the
types and of the columns that every list of transactions has are those of the
shared ``render.transaction_cells``.
"""

from calculating import Check, Part, Severity

TITLE = "Sanity Check"

NO_TRANSACTIONS = "The file has no transactions."

# tiles at the top
TRANSACTIONS = "Transactions checked"
ERRORS = "Errors"
WARNINGS = "Warnings"

NOTHING_FOUND = "No problems found: every transaction passed every check."

# the checks, one section each
CHECKS_HEADING = "The checks"
CHECKS_INTRODUCTION = (
    (
        "Every transaction in the file is checked, no matter what is selected in Portfolio Performance. Click a "
        "check to see what it looks for and which transactions it found. Checks that found something come first."
    ),
    "An error is something that cannot be right. A warning may be right, but deserves a second look.",
)

# in the line of a check, behind its name
SEVERITY_LABELS = {
    Severity.ERROR: "Error",
    Severity.WARNING: "Warning",
}
FOUND_NOTHING = "nothing found"

# column of the table of a check
COLUMN_FINDING = "What is wrong"

CHECK_TITLES = {
    Check.MISSING_PART: "Something is missing",
    Check.UNKNOWN_REFERENCE: "Refers to something that is not in the file",
    Check.SAME_ACCOUNT: "Transfer to the same account",
    Check.BELOW_ZERO: "Figure below zero",
    Check.WRONG_CURRENCY: "Currency does not fit the cash account",
    Check.COSTS_EXCEED_AMOUNT: "Fees and taxes above the amount",
    Check.MORE_SHARES_THAN_HELD: "More shares leave than are held",
    Check.DIVIDEND_WITHOUT_SHARES: "Dividend before the first shares",
    Check.DUPLICATE: "Possibly entered twice",
    Check.IN_THE_FUTURE: "In the future",
    Check.NOTHING_BOOKED: "Amount of zero",
    Check.BROKEN_REFERENCE: "Reference that leads nowhere",
}

CHECK_MEANINGS = {
    Check.MISSING_PART: (
        "Something is missing that this type of transaction needs. Examples: a purchase without a security, "
        "shares, a securities account or a cash account; a transfer without the account it goes to; a dividend "
        "without a security."
    ),
    Check.UNKNOWN_REFERENCE: (
        "The transaction names a security, a securities account or a cash account that is not in the file, for "
        "example a transfer to a deleted account."
    ),
    Check.SAME_ACCOUNT: "The transfer goes to the same account it comes from.",
    Check.BELOW_ZERO: "The shares, the amount, a fee, a tax or a gross value are below zero.",
    Check.WRONG_CURRENCY: "The money is booked in another currency than that of the cash account.",
    Check.COSTS_EXCEED_AMOUNT: (
        "The fees and taxes of a purchase or an inbound delivery are higher than its amount, although the amount "
        "includes them."
    ),
    Check.MORE_SHARES_THAN_HELD: (
        "A sale, an outbound delivery or a transfer takes more shares than the securities account holds at that "
        "moment. The shares are counted from the first transaction on. Within a day, incoming shares are counted "
        "before outgoing ones."
    ),
    Check.DIVIDEND_WITHOUT_SHARES: (
        "The dividend is dated before the first shares of the security came into a securities account."
    ),
    Check.DUPLICATE: "Several transactions of the same day have the same type, security, accounts, shares and amount.",
    Check.IN_THE_FUTURE: "The transaction is dated after today.",
    Check.NOTHING_BOOKED: "The amount is zero, although the transaction is not a delivery or a transfer of shares.",
    Check.BROKEN_REFERENCE: (
        "The note contains a reference (it starts with ppta-) to a transaction that is not in the file, or the "
        "reference fits more than one transaction."
    ),
}

# the parts of a transaction, as they are named in a finding
PART_LABELS = {
    Part.SECURITY: "security",
    Part.SHARES: "shares",
    Part.AMOUNT: "amount",
    Part.UNIT: "fee, tax or gross value",
    Part.PORTFOLIO: "securities account",
    Part.ACCOUNT: "cash account",
    Part.TARGET_PORTFOLIO: "securities account it leads to",
    Part.TARGET_ACCOUNT: "cash account it leads to",
}
PART_SEPARATOR = ", "

# column "What is wrong"; %s is filled in the order given in the comment
MISSING = "Missing: %s."  # the parts
UNKNOWN = "Not in the file: %s."  # the parts
SAME = "From and to the same %s."  # the part
BELOW_ZERO = "Below zero: %s."  # the parts
# currency of the amount, name and currency of the cash account
WRONG_CURRENCY = "The amount is in %s, the cash account %s in %s."
# currency of what arrives, name and currency of the receiving cash account
WRONG_TARGET_CURRENCY = "What arrives is in %s, the cash account %s in %s."
COSTS_EXCEED_AMOUNT = "Fees and taxes are %s."  # their sum
MORE_SHARES_THAN_HELD = "The securities account %s holds only %s; %s are missing."  # its name, the shares held, missing
DIVIDEND_WITHOUT_SHARES = "No shares of this security had arrived by this day."
DUPLICATE = "%s transactions are the same."  # how many
IN_THE_FUTURE = "After today, %s."  # today
NOTHING_BOOKED = "The amount is zero."
NO_SUCH_TRANSACTION = "%s: there is no such transaction."  # the reference
SEVERAL_TRANSACTIONS = "%s fits %d transactions."  # the reference, how many
