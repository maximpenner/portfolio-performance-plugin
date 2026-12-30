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

NOTHING_FOUND = "Nothing was found: every transaction passed every check."

# the checks, one section each
CHECKS_HEADING = "The checks"
CHECKS_INTRODUCTION = (
    "Every transaction of the file is checked, whatever is selected in Portfolio Performance. An error is "
    "something that cannot be. A warning can be right, but is worth a second look. A click on a line shows what "
    "the check looks for and the transactions it found. The checks that found something come first."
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
        "A transaction without something its type needs: a purchase without a security, shares, a securities "
        "account or a cash account, a transfer without the account it leads to, a dividend without a security."
    ),
    Check.UNKNOWN_REFERENCE: (
        "A transaction that names a security, a securities account or a cash account that the file does not "
        "have, for example a transfer to an account that was deleted."
    ),
    Check.SAME_ACCOUNT: "A transfer that leads to the account it comes from.",
    Check.BELOW_ZERO: "Shares, an amount, a fee, a tax or a gross value below zero.",
    Check.WRONG_CURRENCY: "Money that is booked in a cash account in another currency than that of the account.",
    Check.COSTS_EXCEED_AMOUNT: (
        "A purchase or an inbound delivery whose fees and taxes are more than its amount, which contains them."
    ),
    Check.MORE_SHARES_THAN_HELD: (
        "A sale, an outbound delivery or a transfer of more shares than the securities account holds at that "
        "moment. The shares are counted from the first transaction on; within a day, shares come before they go."
    ),
    Check.DIVIDEND_WITHOUT_SHARES: (
        "A dividend for a security of which no share had come into a securities account by that day."
    ),
    Check.DUPLICATE: (
        "Transactions of one day that are the same in type, security, accounts, shares and amount."
    ),
    Check.IN_THE_FUTURE: "A transaction dated after today.",
    Check.NOTHING_BOOKED: "A transaction with an amount of zero that is not a delivery or a transfer of shares.",
    Check.BROKEN_REFERENCE: (
        "A note with a reference, which starts with ppta-, to a transaction that the file does not have, or that "
        "fits more than one."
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
MORE_SHARES_THAN_HELD = "The securities account %s holds %s; %s are missing."  # its name, the shares held, missing
DIVIDEND_WITHOUT_SHARES = "No share of the security had come by this day."
DUPLICATE = "%s transactions are the same."  # how many
IN_THE_FUTURE = "After today, %s."  # today
NOTHING_BOOKED = "The amount is zero."
NO_SUCH_TRANSACTION = "%s: there is no such transaction."  # the reference
SEVERAL_TRANSACTIONS = "%s fits %d transactions."  # the reference, how many
