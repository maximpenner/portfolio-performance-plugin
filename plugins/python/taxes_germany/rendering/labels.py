"""Every text of the page. All words are English, except for the name of the Vorabpauschale.

The other modules of this folder contain no text of their own, so this is the
one file to change for another wording or another language.
"""

from calculating.lump_sum import Reason
from calculating.lump_sum.rules import FundType
from calculating.tranches import Origin
from render import transaction_cells

TITLE = "Taxes Germany"

# names of the tabs
TAB_INSTRUCTIONS = "Instructions"
TAB_SECURITY_TYPE = "Security Type"
TAB_LOCATION = "Location"
TAB_TAX_RATE = "Tax Rate"
TAB_LOSS_POTS = "Loss Pots"
TAB_OBLIGATIONS = "Vorabpauschale"
TAB_PAYMENTS = "Tax Payments"
TAB_TRANCHES = "Tranches"
TAB_OPTIMIZER = "Sale Optimizer"
TAB_CHECKS = "Checks"

# a figure that does not exist or cannot be calculated
MISSING = "\u2013"
SEPARATOR = " \u00b7 "
NOT_KEPT = "Portfolio Performance could not keep what is entered here."

# the names Portfolio Performance uses, as in every plugin
KIND_LABELS = transaction_cells.KIND_LABELS

# ------------------------------------------------------ in several tabs

NO_TRANSACTIONS = "The file has no transactions with securities."
NO_POSITIONS = "No securities account holds shares after the last transaction."

SECURITY = "Security"
PORTFOLIO = "Securities account"
DATE = "Date"
SHARES = "Shares"
ACQUIRED = "Acquired"
LUMP_SUM = "Vorabpauschale"
# the same, with the place where a line may end: a hyphen is written only there
LUMP_SUM_DIVIDED = "Vorab\u00adpauschale"
COST = "Cost"
GAIN = "Gain / loss"
TAXABLE = "Taxable"
# a change of the losses that are left: below zero if some were used
LOSS_POTS = "Loss pots"
# the two pots: losses on stocks, and all others
COMPANY_LOSSES = "Stock losses"
OTHER_LOSSES = "Other losses"
EXEMPTION_ORDER = "Exemption order"
TAX = "Tax"
TAX_OWED = "Tax owed"
TAX_PAID = "Tax paid"
OPEN = "Still open"
# a note of the user
REMARK = "Remark"
TOTAL = "Total"
DETAILS = "Details"
REMOVE = "Remove"
RESET = "Reset"
ADD = "Add"
AMOUNT = "Amount"
YEAR = "Year"
TYPE = "Type"
REFERENCE = "Reference"
REFERENCE_FORM = "ppta-\u2026"

# the years of a Vorabpauschale: the one of the base rate, in which the fund gained; the one of the virtual gain, which
# is made in January; and the one in which the tax on it is paid
BASE_RATE_OF = "Base rate of"
RECEIVED_IN = "Virtual gain in"
PAID_IN = "Tax is paid in"
# the line of a year: what follows from its base rate, for banks in both places
COURSE_OF_YEAR = (
    "Base rate of %(year)d \u2192 virtual gain in January %(received)d \u2192 tax is paid in January %(received)d "
    "(Germany), %(return)d (abroad)"
)
COURSE_WITHOUT_GAIN = "Base rate of %(year)d \u2192 no virtual gain"

# an amount or a column with the currency of the file
IN_CURRENCY = "%s (%s)"

# behind the name of a securities account or a security
ONE_SECURITY = "1 security"
SECURITIES = "%d securities"
ONE_TRANCHE = "1 tranche"
TRANCHES = "%d tranches"
SHARES_HELD = "%s shares"

# what a security is
FUND_TYPE = "Type"
FUND_TYPE_LABELS = {
    FundType.EQUITY: "Equity fund",
    FundType.MIXED: "Mixed fund",
    FundType.REAL_ESTATE: "Real estate fund",
    FundType.FOREIGN_REAL_ESTATE: "Foreign real estate fund",
    FundType.OTHER: "Other fund",
    FundType.COMPANY_SHARE: "Stock",
    FundType.NOT_A_FUND: "Other security",
}
# behind the name of a type: its tax-free part
TAX_FREE = "%s tax-free"
NO_LUMP_SUM = "no Vorabpauschale"

# ---------------------------------------------------------------- security type

SECURITY_TYPE_INTRODUCTION = (
    "What each security is. It decides how much of its gains is free of tax, in every year and in every tab. Portfolio "
    "Performance does not know it, so every security is an equity fund until another type is chosen."
)

# --------------------------------------------------------------------- location

LOCATION = "Location"
IN_GERMANY = "in Germany"
ABROAD = "abroad"
LOCATION_INTRODUCTION = (
    "Where the bank of each securities account is. It decides when the tax is paid: a bank in Germany takes it in "
    "January, and with a bank abroad it is paid a year later, with the tax return. Every bank counts as one in Germany "
    "until \u201c%s\u201d is chosen." % ABROAD
)

# --------------------------------------------------------------------- tax rate

TAX_RATE_INTRODUCTION = "Every tab calculates with this tax rate."
TAX_RATE = "Tax rate in %"
# a button that enters this rate, in percent
TAX_RATE_BUTTON = "%s %%"
# the rates of the buttons
TAX_RATE_HINT = (
    "%s %%: flat tax of 25 %% and solidarity surcharge. %s %% and %s %%: with church tax of 8 %% and 9 %%. "
    "%s %%: no tax."
)
BASE_RATE_IN_PERCENT = "Base rate of %d in %%"
BASE_RATE_HINT = (
    "The Federal Ministry of Finance publishes it in January. Without it the Vorabpauschale of this year cannot be "
    "calculated. It counts when the plugin is opened the next time."
)

# -------------------------------------------------------------------- loss pots

LOSS_POTS_INTRODUCTION = (
    "The losses each bank sets off against gains, so that no tax is due on these. Stock losses lower only gains on "
    "stocks. Other losses, for example on funds, lower every gain. What is left at the end of a year is carried into "
    "the next one. Banks abroad are in one tax return, so a loss at one of them also lowers the gains at the others."
)
COMPANY_AT_START = "Stock losses at the start"
OTHER_AT_START = "Other losses at the start"
COMPANY_GAINS = "Gains on stocks"
OTHER_GAINS = "Other gains and income"
EXTERNAL_LOSSES = "External losses"
# on what the losses leave of all gains and income
TAX_WITHOUT_ORDER = "Tax without exemption order"
COMPANY_AT_END = "Stock losses at the end"
OTHER_AT_END = "Other losses at the end"

# the fields of a year
ENTRIES_HEADING = "What to enter"
ENTRIES = (
    (
        "Losses at the start",
        "First year: those from before the first transaction, which Portfolio Performance does not know. Later years: "
        "only if they are not those carried over, for example 0 after the bank certified the losses for the tax "
        "return. If the tax office has one amount for several banks abroad: enter it at one of them, and 0 at the "
        "others.",
    ),
    (
        EXTERNAL_LOSSES,
        "Those of the year that are not in this file, for example from box spreads. They count at its end, as other "
        "losses.",
    ),
)

# the window of a year
POTS_WINDOW = "Loss pots"
BANK = "Bank"
POTS_WINDOW_INTRODUCTION = (
    "Everything that was taxed in the year, with the losses in both pots after it. Loss pots: below zero if losses "
    "were used, above zero if a loss was added. Tax: below zero if a loss brings back tax of the same year. In a tax "
    "return the losses of the year come first."
)
# the same for one of several banks abroad
SHARE_WINDOW_INTRODUCTION = (
    "Everything that was taxed in the year at this bank. Loss pots: below zero if losses were used, also those of "
    "other banks abroad, above zero if a loss was added."
)

# ------------------------------------------------------------- vorabpauschale

OBLIGATIONS_INTRODUCTION = (
    "The Vorabpauschale (section 18 of the Investment Tax Act) for the shares of a fund held at the end of a year. Per "
    "share: the first price of the year x 70 % x base rate, at most the gain of the year, less the distributions."
)
# with the tax rate
TAX_INTRODUCTION = (
    "Tax owed: the Vorabpauschale that counts, less the tax-free part of the security type, the losses in the tab "
    "\u201c" + TAB_LOSS_POTS + "\u201d and the exemption order, x %s. An approximation with the prices stored in "
    "Portfolio Performance: the figures of the bank may differ slightly."
)
ORDER_INTRODUCTION = "Exemption order: enter for each security how much of it was used. No tax is due on this part."
NO_HOLDINGS = "No securities were held at the end of a year since 2018."

PORTFOLIO_AND_SECURITY = "Securities account, security"
# what no tax is due on, besides the exemption order
LOSSES = "Losses"
STATUS = "Status"
# for all securities of a securities account in a year
RESET_ALL = "Reset all"

# the window of a security: its name, and the year of the base rate
OBLIGATION_WINDOW = "%s: base rate of %d"
HELD_SHARES = "Shares at the end of %d"
COUNTED = "Vorabpauschale that counts"
COUNTED_HINT = "The calculated amount, until another one is entered. A sale deducts it."
ZERO = "Zero"
ZERO_HINT = "It was not taxed, and a sale does not deduct it"
RESET_COUNTED_HINT = "Count the calculated amount again"

# why there is no Vorabpauschale
REASON_LABELS = {
    Reason.NONE: "",
    Reason.NEGATIVE_BASE_RATE: "Base rate not above zero.",
    Reason.NO_GAIN: "No gain in this year.",
    Reason.COVERED_BY_DISTRIBUTIONS: "Covered by the distributions.",
    Reason.NO_BASE_RATE: "Base rate not known yet: see the tab \u201c%s\u201d." % TAB_TAX_RATE,
    Reason.NO_FIRST_PRICE: "No price at the start of the year, or no exchange rate for it.",
    Reason.NO_LAST_PRICE: "No price at the end of the year, or no exchange rate for it.",
}
HINT_REDUCED = "Bought during the year: counted by twelfths."
HINT_PRELIMINARY = "Year not over: latest price."
# the same where there is little room
NOT_OVER = "year not over"
HINT_INCOMPLETE_DISTRIBUTIONS = "A distribution could not be counted."
HINT_SET_OFF = (
    "The exemption order is entered in the line of the security, losses in the tab \u201c%s\u201d." % TAB_LOSS_POTS
)

# the calculation of a year, step by step
MATH_HEADING = "Calculation"
MATH_STEP = "Step"
MATH_FIGURES = "With the figures"
MATH_RESULT = "Result"
RULE_BASE_INCOME = "First price \u00d7 70 % \u00d7 base rate"
RULE_GAIN = "Last price \u2212 first price + distributions per share"
RULE_LUMP_SUM_PER_SHARE = "The smaller of base income and gain, less the distributions; at least 0"
RULE_LUMP_SUM = "Per share \u00d7 shares \u00d7 months counted / 12"
RULE_TAXABLE = "What counts \u00d7 (100 % \u2212 tax-free part of the security type)"
RULE_TAX = "(Taxable \u2212 losses \u2212 exemption order) \u00d7 tax rate"

BASE_INCOME = "Base income per share"
GAIN_PER_SHARE = "Gain per share"
LUMP_SUM_PER_SHARE = "Vorabpauschale per share"

# ----------------------------------------------------------------- tax payments

OCCASIONS_HEADING = "Owed and paid: Vorabpauschale"
OCCASIONS_INTRODUCTION = (
    "The tax on the Vorabpauschale of every year: one line for each bank in Germany, which takes it in January, and "
    "one for the tax return with all banks abroad. A payment that was not assigned automatically is added here: enter "
    "the reference of its transaction, and how much of it was for the Vorabpauschale. This amount is split over the "
    "funds by the tax that is still open. An empty amount stands for all that is still open. A line can have several "
    "payments, also from different banks: add one after the other."
)
NO_OCCASIONS = "No fund was held at the end of a year since 2018."
# a securities account at a bank in Germany, or a tax return
TAX_OF = "Tax of"
TAX_RETURN_FOR = "Banks abroad, tax return for %d"
# the cash accounts, with the payments booked in them
PAID_FROM = "Paid from"

SALES_HEADING = "Owed and paid: sales and income"
SALES_INTRODUCTION = (
    "Every sale, and each dividend and interest of a bank abroad. A bank in Germany takes the tax with the sale: what "
    "is booked there counts as paid. With a bank abroad the tax is pending until your payment to the tax office is "
    "added: in the last line of the year for all of them, or in the line of a single sale. Enter the reference of the "
    "transaction. A sale can have several payments, and a payment can be for several sales. A tax refund is added the "
    "same way."
)
# with the tax rate
SALES_TAX_INTRODUCTION = (
    "Tax owed: what the losses in the tab \u201c" + TAB_LOSS_POTS + "\u201d leave of the gain, x %s, without an "
    "exemption order. If yours is different, enter it. It counts here, and changes nothing in the tab \u201c"
    + TAB_LOSS_POTS + "\u201d."
)
NO_SALES = "Nothing was sold, and no bank abroad paid a dividend or interest."
# the line of a year, as the one of a base rate
SALES_OF_YEAR = "Sales and income of %(year)d \u2192 tax is paid at once (Germany), %(return)d (abroad)"

SUGGESTIONS_HEADING = "Suggestions"
SUGGESTIONS_INTRODUCTION = (
    "These payments do not mention a Vorabpauschale, but their security, date and amount fit one whose tax "
    "is still open. They count once they are accepted."
)
ACCEPT_ALL = "Accept all"

# of a payment that was for nothing so far, and of one that was for something
ASSIGN = "Assign"
CHANGE = "Change"
ALL_PAYMENTS_HEADING = "All tax payments"
ALL_PAYMENTS_INTRODUCTION = (
    "Every tax and tax refund of the file, and each deposit or withdrawal that was added as one, the latest first. "
    "A payment with the word \u201cVorabpauschale\u201d in its note, or in the name of the file it was imported from, "
    "is assigned automatically. For any other click \u201c%s\u201d." % ASSIGN
)
NO_PAYMENTS = "The file has no taxes and no tax refunds."
BOOKED_FOR = "Booked for"
PAID_FOR = "Was for"
OTHER_TAXES = "For other taxes"

# the window of a payment
PAYMENT_WINDOW = "Tax payment"
ASSIGN_HEADING = "What it was for"
ASSIGN_HINT = (
    "Amount: the part of the payment that was for this one. Those without an amount of their own share what is left, "
    "by the calculated tax."
)

# ------------------------------------------------------------------ tranches

TRANCHES_INTRODUCTION = (
    "The shares of each securities account, in the order in which they are sold: first in, first out. They keep their "
    "day of purchase, their cost, their Vorabpauschale and the tax on it, also in another securities account."
)
# with the tax rate
VALUE_INTRODUCTION = (
    "Gain = value at the last price, less the cost and the Vorabpauschale that counts. Tax if sold now = this gain, "
    "less the tax-free part of the security type, x %s; none for a loss. The total of a security is the tax if all its "
    "shares are sold: a loss on one tranche then lowers the tax on the others. What is in the tab \u201c"
    + TAB_LOSS_POTS + "\u201d is not counted here."
)
PENDING_INTRODUCTION = (
    "Still open = the Vorabpauschale tax for the years before this one that is not paid yet, also if it is not due "
    "yet. Expected = the tax for this year, if the shares are kept until its end, with the latest price. A year that "
    "cannot be calculated is left out. \u201c" + DETAILS + "\u201d shows them one by one."
)
ALL_CHECKS_PASSED = (
    "All checks passed: after each of the %d transactions the tranches added up to the shares booked, "
    "and the result equals the shares Portfolio Performance counts."
)
ALL_STEPS_PASSED = (
    "After each of the %d transactions the tranches added up to the shares booked. Portfolio "
    "Performance handed over no figures of its own to compare the result with."
)
CHECKS_FAILED = (
    "The tranches do not add up: %d of %d transactions and %d of %d comparisons with Portfolio "
    "Performance differ. See the tab \u201c%s\u201d."
)

SELL_ORDER = "Sold as"
COST_PER_SHARE = "Cost per share"
VALUE_NOW = "Value now"
CHANGE_PERCENT = "Change in %"
TAX_NOW = "Tax if sold now"
# of the shares of a tranche: for all years before this one, and for this one
LUMP_SUM_TAX_PAID = "Vorabpauschale tax paid"
LUMP_SUM_TAX_OPEN = "Vorabpauschale tax still open"
LUMP_SUM_TAX_EXPECTED = "Vorabpauschale tax expected for %d"
# the price, and its date
LAST_PRICE = "Last price %s on %s"
NO_LAST_PRICE = "No price known"

ORIGIN_LABELS = {
    Origin.PURCHASE: "Purchase",
    Origin.DELIVERY: "Delivery",
    Origin.UNKNOWN: "Transfer of shares the sending account did not hold",
}

# the window of a tranche
TRANCHE_WINDOW = "Tranche"
ORIGIN = "By"
BUY_PRICE = "Buy price without fees"
COST_WITH_FEES = "Cost per share with fees"
EARLIER_LUMP_SUMS = "Vorabpauschale per share from before the file"
YEARS_HEADING = "Vorabpauschale of this tranche"
YEARS_INTRODUCTION = (
    "One line for each year at whose end these shares were held. The amounts are the part of these shares in those of "
    "all shares of the security in the securities account. The line of this year is a preview with the latest price: a "
    "sale before its end deducts nothing for it."
)
HELD_AT_THE_END = "Held at its end in"
MONTHS = "Months counted"
# with which payment the tax was paid. Without one: how it stands
PAYMENT = "Payment"
HISTORY_HEADING = "History"
HISTORY_INTRODUCTION = (
    "Every transaction that brought shares of this tranche, took some of them or moved them, the last one "
    "booked first. What happened later to shares that went elsewhere is not listed."
)
TRANSACTION = "Transaction"
SHARES_AFTERWARDS = "Shares of the tranche afterwards"
# a transfer: the sending and the receiving securities account
FROM_TO = "%s \u2192 %s"
# a securities account and the shares of the tranche in it
HELD_IN = "%s: %s"

# deliveries and transfers
MOVES_HEADING = "Deliveries and transfers"
MOVES_INTRODUCTION = (
    "Only for transactions that do not say everything about the shares they move. What is entered here changes "
    "the tranches: it counts when the plugin is opened the next time."
)
OPEN_AGAIN = "Something was changed: open the plugin again to count with it."
ARRIVALS_HEADING = "Inbound deliveries"
ARRIVALS_INTRODUCTION = (
    "A delivery counts as a purchase of its day for the value booked with it. If the shares came from another "
    "securities account of this file, choose the outbound delivery they left with. If they were bought "
    "earlier elsewhere, were a gift or were inherited, enter the day and the cost of that purchase, and the "
    "Vorabpauschale that was taxed since. An empty cost stands for the value booked."
)
ARRIVAL_CHOICE = "The shares"
BOUGHT_THAT_DAY = "were bought on this day"
# securities account, day and shares of the outbound delivery
CAME_FROM = "came from %s, %s (%s shares)"
BOUGHT_EARLIER = "were bought earlier"
BOUGHT_ON = "Bought on"
DEPARTURES_HEADING = "Transfers and outbound deliveries of a part of the shares"
DEPARTURES_INTRODUCTION = (
    "They take the oldest shares, as banks usually do. If the bank moved others, enter how many shares of "
    "each purchase it took. What is missing to the shares of the transaction is taken from the oldest."
)
HELD_BEFORE = "Held before"
TAKEN = "Taken"
TAKEN_IN_FACT = "Shares the bank took"

# ------------------------------------------------------------ sale optimizer

OPTIMIZER_INTRODUCTION = (
    "Which shares to sell when cash is needed: the sale that costs the least tax and, if several cost the same, the "
    "one that leaves the smallest unused loss. The oldest shares of a security are always sold first. "
    "Prices can be changed to try something out. Nothing is changed in Portfolio "
    "Performance, and what is entered here is kept for this file."
)
# with the tax rate
OPTIMIZER_LOSSES = (
    "Gains and losses of the sale are set off against each other, against the losses in the tab \u201c" + TAB_LOSS_POTS
    + "\u201d, and against what the bank taxed in this year. A loss on stocks lowers only gains on stocks, any other "
    "loss lowers every gain. What is left after the exemption order is taxed with %s."
)
PORTFOLIO_HINT = "The shares are sold out of this one only."
CASH = "Cash needed"
CASH_HINT = "What is to be left after tax."
# for the running year
ORDER_OF_YEAR = "Exemption order for %d"
ORDER_OF_YEAR_HINT = (
    "The whole amount this bank has for the year. What it has not covered yet counts for the sale. For a bank abroad: "
    "what the banks in Germany leave of your allowance."
)
MARKET = "Market change"
MARKET_HINT = "Changes the last known price of every security that has no change of its own."
WHOLE = "Shares sold"
WHOLE_BUTTON = "Whole shares only"
WHOLE_HINT = (
    "Pressed: the best sale is rounded up to whole shares, so a little more is paid out. "
    "Click again to allow parts of a share."
)

SINGLE_HEADING = "Price of single securities"
SINGLE_INTRODUCTION = (
    "The change of a security against its last known price, in percent: -20 for a fifth less. It counts in "
    "place of the market change. An empty field follows the market."
)
LAST_KNOWN_PRICE = "Last known price"
PRICE_CHANGE = "Change in %"
SIMULATED_PRICE = "Simulated price"
SIMULATED_VALUE = "Value"
RESET_PRICE_HINT = "Follow the market again"

RESULT_HEADING = "What to sell"
PAID_OUT = "Paid out after tax"
SOLD_FOR = "Sold for"
COMPANY_AFTERWARDS = "Stock losses afterwards"
OTHER_AFTERWARDS = "Other losses afterwards"
ORDER_AFTERWARDS = "Exemption order afterwards"
SHARES_TO_SELL = "Shares to sell"
SHARES_NOW = "Shares held"

SOLD_TRANCHES_HEADING = "Which tranches this takes, the oldest first"
SOLD_TRANCHES_INTRODUCTION = (
    "There is nothing to choose here: the oldest shares of a security are always sold first, so the number "
    "of shares above decides which tranches go. A tranche that is sold in part stays with the rest of its "
    "shares."
)
SHARES_SOLD = "Shares sold"
SHARES_LEFT = "Shares left"

# -------------------------------------------------------------------- checks

FINDINGS_HEADING = "What needs attention"
NO_FINDINGS = "Nothing was found."
FINDING = "Finding"
FINDING_ABOUT = "About"
FINDING_MORE = "More"
FORGET = "Remove entries that belong to nothing"

COMPARISON_HEADING = "Result against Portfolio Performance"
COMPARISON_INTRODUCTION = (
    "The shares of all tranches of a security in a securities account, and the shares Portfolio "
    "Performance counts there itself, both on %s."
)
NO_COMPARISON = "Portfolio Performance handed over no figures of its own to compare with."
NOTHING_TO_COMPARE = "Neither side holds any shares."

STEPS_HEADING = "After each transaction"
STEPS_INTRODUCTION = (
    "The transactions with securities, the last one booked first. They are booked by day, and within a "
    "day what comes in, then the transfers, then what goes out. After each one the shares of the "
    "tranches are compared with the shares booked so far, which are simply added and subtracted."
)
NUMBER = "No."
EXPECTED = "Booked"
IN_TRANCHES = "In tranches"
STATED = "Portfolio Performance"
RESULT = "Check"
OK = "OK"
DIFFERS = "Differs"
TRANSFER_OUT = "Transfer (outbound)"
TRANSFER_IN = "Transfer (inbound)"

# -------------------------------------------------------------- instructions

LUMP_SUM_HEADING = "What the Vorabpauschale is"
LUMP_SUM_EXPLAINED = (
    "A fund that gains is taxed every year, even if nothing is sold: on a virtual gain, the Vorabpauschale. A later "
    "sale deducts it, so nothing is taxed twice."
)
LUMP_SUM_RULES = (
    ("Per share", "First price of the year \u00d7 70 % \u00d7 base rate; at most the gain of the year; less the "
     "distributions"),
    ("Shares", "Those held at the end of the year. Bought during the year, they count by twelfths"),
    ("Tax", "Vorabpauschale, less the tax-free part of the security type, \u00d7 26.375 %; more with church tax"),
)  # fmt: skip

TIMING_HEADING = "Base rates and timing"
TIMING_EXPLAINED = (
    "The virtual gain of a year is made in the next January. A bank in Germany takes the tax at once. With a bank "
    "abroad you pay it a year later, with the tax return."
)
GAIN_OF = "Base rate and actual gain of"
BASE_RATE = "Base rate"
RECEIVED_ON = "Virtual gain on"
PAID_IN_GERMANY = "Bank in Germany: tax is paid in"
TAKEN_BY_BANK = "January %d, taken by the bank"
PAID_ABROAD = "Bank abroad: tax is paid in"
WITH_RETURN = "%d, with the tax return for %d"
NO_VIRTUAL_GAIN = "none, the base rate is not above zero"
RATE_NOT_KNOWN = "not known yet, see the tab \u201c%s\u201d" % TAB_TAX_RATE

EXAMPLE_HEADING = "Example"
EXAMPLE = (
    ("January 2023", "You buy 100 shares of an equity fund for 100 EUR each."),
    (
        "End of 2023",
        "The base rate is 2.55 %, and a share is worth 120 EUR. Vorabpauschale: 100 \u00d7 70 % \u00d7 2.55 % = "
        "1.785 EUR per share, 178.50 EUR in all.",
    ),
    (
        "2 January 2024",
        "The virtual gain of 178.50 EUR is made. 30 % of it is tax-free. Tax: 178.50 \u00d7 70 % \u00d7 26.375 % = "
        "32.96 EUR.",
    ),
    (
        "January 2024",
        "A bank in Germany takes the 32.96 EUR. With a bank abroad you pay them in 2025, with the tax return for 2024.",
    ),
    (
        "June 2024",
        "You sell all shares for 12,500 EUR. Gain: 12,500 \u2212 10,000 \u2212 178.50 = 2,321.50 EUR, of which 30 % "
        "is tax-free again.",
    ),
)

USE_HEADING = "How to use the plugin"
USE_EXPLAINED = "Go through the tabs from left to right:"
USE = (
    (
        TAB_SECURITY_TYPE,
        "Choose another type for everything that is no equity fund, for example a stock. It decides how much is free "
        "of tax.",
    ),
    (
        TAB_LOCATION,
        "Choose \u201c%s\u201d for every bank that is not in Germany. It decides when the tax is paid." % ABROAD,
    ),
    (TAB_TAX_RATE, "With church tax, choose another tax rate. In January, enter the new base rate if it is asked for."),
    (
        TAB_LOSS_POTS,
        "Enter the losses each bank had at the start, and losses from elsewhere, for example from box spreads. The "
        "gains and losses of the file are counted already.",
    ),
    (
        TAB_OBLIGATIONS,
        "What is owed for each year. Enter how much of the exemption order was used for a security. Open "
        "\u201c%s\u201d only if another amount was taxed: enter it, or \u201c%s\u201d if the tax office forgot it."
        % (DETAILS, ZERO),
    ),
    (
        TAB_PAYMENTS,
        "What is owed and paid: for each Vorabpauschale and for each sale. Say what each payment was for, see below.",
    ),
    (
        TAB_TRANCHES,
        "What is held, by purchase, and the tax that is still open for it. For shares that were delivered from "
        "elsewhere, enter when they were bought.",
    ),
    (TAB_OPTIMIZER, "Which shares to sell for an amount of cash with the least tax."),
    (TAB_CHECKS, "What still needs attention."),
)

ASSIGNING_HEADING = "How payments are assigned"
ASSIGNING = (
    (
        "Automatic",
        "A tax that is booked with the security and has the word \u201cVorabpauschale\u201d in its note, for example "
        "\u201cVorabpauschale 2024\u201d. The year is the one of the base rate.",
    ),
    ("Suggested", "A tax without this word whose security, date and amount fit. Click \u201cAccept\u201d."),
    (
        "By hand",
        "Click \u201c%s\u201d beside any other payment, and choose what it was for. Later the button is called "
        "\u201c%s\u201d." % (ASSIGN, CHANGE),
    ),
    (
        "With the tax return",
        "Book the payment to the tax office in Portfolio Performance. Then enter its reference in the line of the tax "
        "return: under \u201c%s\u201d with the part that was for it, and under \u201c%s\u201d for the rest. The plugin "
        "\u201cAll Transactions\u201d shows the reference." % (OCCASIONS_HEADING, SALES_HEADING),
    ),
)

# ---------------------------------------------------- texts the scripts write

PAGE_TEXTS = {
    "separator": SEPARATOR,
    "remove": REMOVE,
    "accept": "Accept",
    "ignore": "Ignore",
    "assign": ASSIGN,
    "change": CHANGE,
    "amount": AMOUNT,
    # what a payment can be assigned to: a Vorabpauschale, or one of these
    "choose": "please choose",
    "events": "Sales and income",
    # the tax a bank took with a sale itself
    "booked": "with the sale",
    # how a payment came to what it was for
    "automatic": "automatic",
    "byHand": "by hand",
    "taxReturn": "with the tax return",
    # what is wrong with an entry
    "unknownReference": "No tax, tax refund, deposit or withdrawal of this file has this reference.",
    "addedTwice": "This payment was added already.",
    "noAmount": "This is no amount.",
    "noRate": "There is no exchange rate for the currency of this payment.",
    "nothingLeft": "Nothing is left of this payment: enter an amount.",
    "nothingOpen": "No open tax is known here: enter an amount.",
    "nothingChosen": "Choose what the payment was for.",
    # names a Vorabpauschale by its year, and several of a year together
    "ofYear": "base rate {year}",
    "securities": "{count} securities",
    # the same for sales and income
    "eventsOfYear": "{count} sales and income of {year}",
    # behind a year: how many tax payments it has
    "payments": {"one": "1 payment", "several": "{count} payments"},
    # the window with the loss pots of a year
    "atStart": "At the start",
    "lumpSum": LUMP_SUM,
    "externalLosses": EXTERNAL_LOSSES,
    # when the virtual gain is made, and when a bank in Germany takes the tax on it
    "january": "January {receivedIn}",
    "dueInGermany": "Tax is paid in January {receivedIn}, taken by the bank",
    "dueAbroad": "Tax is paid in {returnPaidIn}, with the tax return for {receivedIn}",
    # above the obligations; {count} is the number of findings
    "attention": {
        "one": "1 point needs attention: see the tab \u201c%s\u201d." % TAB_CHECKS,
        "several": "{count} points need attention: see the tab \u201c%s\u201d." % TAB_CHECKS,
    },
    # how the tax on a Vorabpauschale stands, see checks.js, or on a sale, see events.js
    "status": {
        "running": NOT_OVER,
        "noFund": "no fund",
        "unknown": "cannot be calculated",
        "zero": "set to zero",
        "nothing": "no tax due",
        "later": "not due yet",
        "open": "open",
        "paid": "paid",
        "differs": "another amount was paid",
        # of a sale: with a bank abroad, and if a loss brings back tax
        "pending": "pending: tax return",
        "refund": "tax comes back",
    },
    # of a year or a securities account: how many of its securities need attention
    "toCheck": "{count} to check",
    # what checks.js finds: what it is, and more about it
    "findings": {
        "open": ["The tax is open", "{tax}, and no payment is known. {due}."],
        "differs": ["Another amount was paid", "{tax} is due, {paid} was paid."],
        "unknown": [
            "The Vorabpauschale cannot be calculated",
            "A price, its exchange rate or the base rate is missing. A sale deducts nothing until an amount is "
            "entered. A missing base rate is entered in the tab \u201c%s\u201d." % TAB_TAX_RATE,
        ],
        "zeroPaid": ["Set to zero, but tax was paid", "{paid} was paid."],
        "noFundPaid": [
            "Tax was paid, but the security is no fund",
            "{paid} was paid. Choose the type in the tab \u201c%s\u201d." % TAB_SECURITY_TYPE,
        ],
        "no_security": [
            "A payment names no security",
            "It was for a Vorabpauschale. Assign it in the tab \u201c%s\u201d." % TAB_PAYMENTS,
        ],
        "not_held": [
            "A payment cannot be assigned",
            "It was for a Vorabpauschale, but the security was not held at the end of {year}.",
        ],
        "several_accounts": [
            "A payment cannot be assigned",
            "It was for a Vorabpauschale, but several securities accounts held the security at the end of {year}, and "
            "none of them uses this cash account.",
        ],
        "noRate": ["A payment cannot be counted", "There is no exchange rate for its currency."],
        "moreThanPaid": ["More was assigned than was paid", "{left} too much."],
        "suggested": [
            "Payments that may be for a Vorabpauschale: {count}",
            "Accept or ignore them in the tab \u201c%s\u201d." % TAB_PAYMENTS,
        ],
        "events": [
            "Tax on sales and income of {year} to check: {count}",
            "It is open, another amount was paid, or a dividend or interest cannot be calculated. "
            "See \u201c%s\u201d in the tab \u201c%s\u201d."
            % (SALES_HEADING, TAB_PAYMENTS),
        ],
        "gone": [
            "Entries that belong to nothing in the file any more: {count}",
            "Their transaction, security or year is gone.",
        ],
        "noCost": [
            "The cost of some shares is unknown",
            "They came from an account that did not hold them, or their currency has no exchange rate.",
        ],
        "noPrice": ["The value is unknown", "The security has no price, or its currency no exchange rate."],
        "before2018": [
            "Shares bought before 2018",
            "For a fund further rules hold, so gain and tax are wrong.",
        ],
        "underWay": [
            "Shares were in no securities account at the end of {year}",
            "No Vorabpauschale is counted for that year.",
        ],
        "noGain": [
            "The gain of a sale is unknown",
            "A cost or an exchange rate is missing, or more was sold than the securities account held.",
        ],
        "delivery": [
            "A delivery looks like a move from another securities account",
            "It counts as a purchase. Choose where the shares came from: tab \u201c%s\u201d, \u201c%s\u201d."
            % (TAB_TRANCHES, MOVES_HEADING),
        ],
    },
    "optimizer": {
        "changed": "own price changes: {count}",
        # above the figures: what is missing for them, or what kind of sale is the best one
        "noCash": "Enter above how much cash is needed.",
        "taxed": "This cash cannot be raised without tax. No other sale costs less.",
        "withoutTax": "At a tax rate of 0 % no tax is due. No other sale has a smaller gain that would be taxed.",
        "refund": (
            "No tax is due. The loss also lowers the tax on other gains of this year, by {refund}. This comes back "
            "later and is not counted as cash. No other sale lowers it more."
        ),
        # the losses are used up then, except for those on stocks
        "exempted": "No tax is due: the exemption order covers {exempted} of the gain.",
        "balanced": "No tax is due and no loss is left unused: gains and losses cancel each other out.",
        "atALoss": (
            "No tax is due, because the losses are larger than the gains. Every other sale leaves a larger unused "
            "loss. It lowers the tax on later gains."
        ),
        # follows a sale with a tax or with an exemption order if a loss is left all the same
        "stockLossLeft": "A loss on stocks is left unused, because it lowers only gains on stocks.",
        # follows one of these
        "rounded": "Rounding up to whole shares changes this a little.",
        "notEnough": (
            "All shares together bring only {most} after tax. The figures are for the sale of all of them."
        ),
        "leftOut": "Left out, because the price, the exchange rate or the cost is missing: {names}.",
    },
}
