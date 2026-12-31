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
NOT_KEPT = "Portfolio Performance could not save your entries."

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
    "Choose the type of each security. It decides how much of a gain is tax-free, in every year and in every tab.",
    (
        "Portfolio Performance does not know the type. Every security therefore counts as an equity fund until you "
        "choose another type."
    ),
)

# --------------------------------------------------------------------- location

LOCATION = "Location"
IN_GERMANY = "in Germany"
ABROAD = "abroad"
LOCATION_INTRODUCTION = (
    "Choose where the bank of each securities account is. This decides when the tax is paid:",
    (
        (IN_GERMANY, "The bank takes the tax itself: for the Vorabpauschale in January, for a sale at once."),
        (ABROAD, "You pay the tax a year later, with your tax return."),
    ),
    "Every bank counts as one in Germany until you choose \u201c" + ABROAD + "\u201d.",
)

# --------------------------------------------------------------------- tax rate

TAX_RATE_INTRODUCTION = "Every tab calculates with this tax rate."
TAX_RATE = "Tax rate in %"
# a button that enters this rate, in percent
TAX_RATE_BUTTON = "%s %%"
# the rates of the buttons
TAX_RATE_HINT = (
    "%s %% is the flat tax of 25 %% with the solidarity surcharge. With church tax it is %s %% (church tax of 8 %%) "
    "or %s %% (9 %%). Choose %s %% if you pay no tax."
)
BASE_RATE_IN_PERCENT = "Base rate of %d in %%"
BASE_RATE_HINT = (
    "The Federal Ministry of Finance publishes it in January. Without it, the Vorabpauschale of this year cannot "
    "be calculated. Your entry takes effect the next time you open the plugin."
)

# -------------------------------------------------------------------- loss pots

LOSS_POTS_INTRODUCTION = (
    "Each bank sets off your losses against your gains, so that you pay less tax. There are two kinds of losses:",
    (
        (COMPANY_LOSSES, "They only reduce gains on stocks."),
        (OTHER_LOSSES, "For example losses on funds. They reduce every gain."),
    ),
    "What is left at the end of a year is carried into the next one.",
    (
        "All banks abroad belong to the same tax return. A loss at one of them therefore also reduces the gains at "
        "the others."
    ),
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
        (
            "In the first year, enter the losses from before the first transaction: Portfolio Performance does not "
            "know them. In later years, only enter something if the amount carried over is wrong, for example 0 "
            "after the bank certified the losses for the tax return. If the tax office states one amount for "
            "several banks abroad, enter it at one of them and 0 at the others."
        ),
    ),
    (
        EXTERNAL_LOSSES,
        (
            "Losses of the year that are not in this file, for example from box spreads. They count at the end of "
            "the year, as other losses."
        ),
    ),
)

# the window of a year
POTS_WINDOW = "Loss pots"
BANK = "Bank"
POTS_WINDOW_INTRODUCTION = (
    "Everything that was taxed in this year, and what is left in both loss pots after each step.",
    (
        (LOSS_POTS, "Above zero, a loss was added. Below zero, losses were used."),
        (TAX_WITHOUT_ORDER, "Below zero, a loss brings back tax from earlier in the year."),
    ),
    "In a tax return, the losses of the year are used first.",
)
# the same for one of several banks abroad
SHARE_WINDOW_INTRODUCTION = (
    "Everything that was taxed in this year at this bank.",
    (
        (
            LOSS_POTS,
            "Above zero, a loss was added. Below zero, losses were used, including those of other banks abroad.",
        ),
    ),
)

# ------------------------------------------------------------- vorabpauschale

LUMP_SUM_PER_SHARE = "Vorabpauschale per share"
OBLIGATIONS_INTRODUCTION = (
    (
        "Funds are taxed every year, even if you do not sell them. The taxed amount is called Vorabpauschale "
        "(section 18 of the Investment Tax Act). It is calculated for the shares you hold at the end of a year."
    ),
    (
        (
            LUMP_SUM_PER_SHARE,
            (
                "First price of the year \u00d7 70 % \u00d7 base rate, but at most the gain of the year. The "
                "distributions are then subtracted."
            ),
        ),
        (
            TAX_OWED,
            (
                "The Vorabpauschale without the tax-free part of the security type, without the losses in the tab "
                "\u201c" + TAB_LOSS_POTS + "\u201d and without the exemption order, \u00d7 %s."
            ),
        ),
        (EXEMPTION_ORDER, "Enter for each security how much of it was used. You pay no tax on this part."),
    ),
    (
        "The figures are estimates, based on the prices in Portfolio Performance. Those of your bank may differ "
        "slightly."
    ),
)
NO_HOLDINGS = "No securities were held at the end of a year since 2018."

# what no tax is due on, besides the exemption order
LOSSES = "Losses"
STATUS = "Status"
# for all securities of a securities account in a year
RESET_ALL = "Reset all"

# the window of a security: its name, and the year of the base rate
OBLIGATION_WINDOW = "%s: base rate of %d"
HELD_SHARES = "Shares at the end of %d"
COUNTED = "Vorabpauschale that counts"
COUNTED_HINT = "The calculated amount, unless you enter another one. It is deducted when you sell."
ZERO = "Zero"
ZERO_HINT = "It was not taxed, so a sale does not deduct it"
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
HINT_REDUCED = "Bought during the year: only the months from the purchase on count."
HINT_PRELIMINARY = "Year not over: latest price."
# the same where there is little room
NOT_OVER = "year not over"
HINT_INCOMPLETE_DISTRIBUTIONS = "A distribution could not be counted."
HINT_SET_OFF = (
    "Enter the exemption order in the line of the security, and losses in the tab \u201c%s\u201d." % TAB_LOSS_POTS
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

# ----------------------------------------------------------------- tax payments

OCCASIONS_HEADING = "Owed and paid: Vorabpauschale"
OCCASIONS_INTRODUCTION = (
    (
        "The tax on the Vorabpauschale of every year, for each securities account. A bank in Germany takes the tax "
        "itself in January. For a bank abroad, you pay it a year later, with your tax return."
    ),
    "If a payment was not assigned automatically, open the year and the securities account, and add it there:",
    (
        (REFERENCE, "The reference of the transaction. The plugin \u201cAll Transactions\u201d shows it."),
        (
            AMOUNT,
            (
                "How much of the payment was for the Vorabpauschale. Leave it empty for all that is still open. "
                "The amount is split over the funds by the tax that is still open."
            ),
        ),
        (
            "Several payments",
            "Add them one after the other. They can also come from different cash accounts.",
        ),
        (
            "Several banks",
            (
                "If you paid the tax for several banks abroad at once, add the same reference to each of them, with "
                "its part of the amount."
            ),
        ),
    ),
)
NO_OCCASIONS = "No fund was held at the end of a year since 2018."
# of all sales and income of one bank abroad
TAX_RETURN_FOR = "Total, tax return for %d"
# the cash accounts, with the payments booked in them
PAID_FROM = "Paid from"

SALES_HEADING = "Owed and paid: sales and income"
SALES_INTRODUCTION = (
    "All sales of every year, and the dividends and interest of banks abroad, for each securities account.",
    (
        ("Bank in Germany", "The bank takes the tax with the sale. The tax that is booked there counts as paid."),
        (
            "Bank abroad",
            (
                "The tax is pending until you add your payment to the tax office. Enter its reference in the line "
                "\u201cTotal\u201d for everything at this bank, or in the line of a single sale."
            ),
        ),
        (
            "Several payments",
            (
                "A sale can have several payments, and a payment can be for several sales and several banks. A tax "
                "refund is added in the same way."
            ),
        ),
        (
            TAX_OWED,
            (
                "What the losses in the tab \u201c" + TAB_LOSS_POTS + "\u201d leave of the gain, \u00d7 %s. The "
                "exemption order is not included. If your bank or the tax office calculated another amount, enter "
                "it here. It changes nothing in the tab \u201c" + TAB_LOSS_POTS + "\u201d."
            ),
        ),
    ),
)
NO_SALES = "Nothing was sold, and no bank abroad paid a dividend or interest."
# the line of a year, as the one of a base rate
SALES_OF_YEAR = "Sales and income of %(year)d \u2192 tax is paid at once (Germany), %(return)d (abroad)"

SUGGESTIONS_HEADING = "Suggestions"
SUGGESTIONS_INTRODUCTION = (
    "These payments do not mention a Vorabpauschale, but their security, date and amount fit one whose tax is "
    "still open. They only count once you accept them."
)
ACCEPT_ALL = "Accept all"

# of a payment that was for nothing so far, and of one that was for something
ASSIGN = "Assign"
CHANGE = "Change"
ALL_PAYMENTS_HEADING = "All tax payments"
ALL_PAYMENTS_INTRODUCTION = (
    (
        "All taxes and tax refunds of the file, the newest first. A deposit or a withdrawal is listed once you "
        "have added it as a payment."
    ),
    (
        "A payment is assigned automatically if its note, or the name of the file it was imported from, contains "
        "the word \u201cVorabpauschale\u201d. For all others, click \u201c" + ASSIGN + "\u201d."
    ),
)
NO_PAYMENTS = "The file has no taxes and no tax refunds."
BOOKED_FOR = "Booked for"
PAID_FOR = "Was for"
OTHER_TAXES = "For other taxes"

# the window of a payment
PAYMENT_WINDOW = "Tax payment"
ASSIGN_HEADING = "What it was for"
ASSIGN_HINT = (
    "Enter the part of the payment that was for each item. Items without an amount share what is left, by the "
    "calculated tax."
)

# ------------------------------------------------------------------ tranches

ALL_CHECKS_PASSED = (
    "All checks passed. After each of the %d transactions, the tranches added up to the shares booked. The result "
    "also equals the shares Portfolio Performance counts."
)
ALL_STEPS_PASSED = (
    "After each of the %d transactions, the tranches added up to the shares booked. Portfolio Performance provided "
    "no figures of its own to compare the result with."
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

TRANCHES_INTRODUCTION = (
    (
        "The shares in each securities account, in the order in which they are sold: first in, first out. If you "
        "move shares to another account, they keep their day of purchase, their cost, their Vorabpauschale and the "
        "tax on it."
    ),
    (
        (GAIN, "Value at the last price, minus the cost and the Vorabpauschale that counts."),
        (
            TAX_NOW,
            (
                "The gain without the tax-free part of the security type, \u00d7 %s. There is no tax on a loss. "
                "The total of a security assumes that you sell all its shares: a loss on one tranche then reduces "
                "the tax on the others. The losses in the tab \u201c" + TAB_LOSS_POTS + "\u201d are not included."
            ),
        ),
        (LUMP_SUM_TAX_OPEN, "The tax for earlier years that is not paid yet, even if it is not due yet."),
        (
            "Vorabpauschale tax expected",
            "The tax for this year if you keep the shares until its end, at the latest price.",
        ),
    ),
    "A year that cannot be calculated is left out. \u201c" + DETAILS + "\u201d shows the years one by one.",
)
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
    (
        "One line for each year at the end of which you held these shares. The amounts are the part of this "
        "tranche in the total of the security in the securities account."
    ),
    (
        "The line of this year is a preview with the latest price. If you sell before the end of the year, nothing "
        "is deducted for it."
    ),
)
HELD_AT_THE_END = "Held at its end in"
MONTHS = "Months counted"
# with which payment the tax was paid. Without one: how it stands
PAYMENT = "Payment"
HISTORY_HEADING = "History"
HISTORY_INTRODUCTION = (
    "Every transaction that added, removed or moved shares of this tranche, the newest first. What happened to "
    "shares after they left is not listed."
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
    "Some deliveries and transfers do not say everything about the shares they move. You can add what is missing "
    "here. Your entries change the tranches the next time you open the plugin."
)
OPEN_AGAIN = "You have changed something. Open the plugin again to calculate with it."
ARRIVALS_HEADING = "Inbound deliveries"
ARRIVALS_INTRODUCTION = (
    (
        "Without an entry, a delivery counts as a purchase on its day, for the value that is booked with it. "
        "Choose something else in these cases:"
    ),
    (
        (
            "From another account",
            (
                "The shares came from another securities account of this file. Choose the outbound delivery they "
                "left with."
            ),
        ),
        (
            "Bought earlier",
            (
                "The shares were bought elsewhere before, or they were a gift or inherited. Enter the day and the "
                "cost of that purchase, and the Vorabpauschale that was taxed since. If you leave the cost empty, "
                "the booked value counts."
            ),
        ),
    ),
)
ARRIVAL_CHOICE = "The shares"
BOUGHT_THAT_DAY = "were bought on this day"
# securities account, day and shares of the outbound delivery
CAME_FROM = "came from %s, %s (%s shares)"
BOUGHT_EARLIER = "were bought earlier"
BOUGHT_ON = "Bought on"
DEPARTURES_HEADING = "Transfers and outbound deliveries of a part of the shares"
DEPARTURES_INTRODUCTION = (
    "These transactions take the oldest shares, as banks usually do. If your bank took others, enter how many "
    "shares it took of each purchase. If your numbers do not add up to the shares of the transaction, the rest is "
    "taken from the oldest."
)
HELD_BEFORE = "Held before"
TAKEN = "Taken"
TAKEN_IN_FACT = "Shares the bank took"

# ------------------------------------------------------------ sale optimizer

OPTIMIZER_INTRODUCTION = (
    (
        "Find out which shares to sell when you need cash. The plugin looks for the sale with the least tax. If "
        "several sales cost the same, it takes the one that leaves the smallest unused loss. The oldest shares of "
        "a security are always sold first."
    ),
    (
        "You can change prices to try something out. Nothing changes in Portfolio Performance, and your entries "
        "are saved for this file."
    ),
    (
        "The gains and losses of the sale are set off against each other, against the losses in the tab "
        "\u201c" + TAB_LOSS_POTS + "\u201d, and against what the bank has already taxed this year. Losses on "
        "stocks only reduce gains on stocks, all other losses reduce every gain. What is left after the exemption "
        "order is taxed with %s."
    ),
)
PORTFOLIO_HINT = "Only shares from this account are sold."
CASH = "Cash needed"
CASH_HINT = "The amount you want to have after tax."
# for the running year
ORDER_OF_YEAR = "Exemption order for %d"
ORDER_OF_YEAR_HINT = (
    "Enter the whole amount this bank has for the year. The sale uses what is left of it. For a bank abroad, enter "
    "the part of your allowance that your banks in Germany do not use."
)
MARKET = "Market change"
MARKET_HINT = "Changes the last known price of all securities, except those with a change of their own."
WHOLE = "Shares sold"
WHOLE_BUTTON = "Whole shares only"
WHOLE_HINT = (
    "Rounds the best sale up to whole shares, so you get a little more cash. Click again to allow parts of a share."
)

SINGLE_HEADING = "Price of single securities"
SINGLE_INTRODUCTION = (
    "Enter how much the price of a security changes, in percent of its last known price: -20 means a fifth less. "
    "This replaces the market change for this security. If you leave the field empty, the market change counts."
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
    "You cannot choose anything here: the oldest shares of a security are always sold first, so the number of "
    "shares above decides which tranches are sold. If only a part of a tranche is sold, the rest of its shares "
    "stays."
)
SHARES_SOLD = "Shares sold"
SHARES_LEFT = "Shares left"

# -------------------------------------------------------------------- checks

FINDINGS_HEADING = "What needs attention"
NO_FINDINGS = "Nothing was found."
FINDING = "Finding"
FINDING_ABOUT = "About"
FINDING_MORE = "More"
FORGET = "Remove these entries"

COMPARISON_HEADING = "Result against Portfolio Performance"
COMPARISON_INTRODUCTION = (
    "The table compares two numbers for each security in a securities account, both on %s: the shares of all "
    "tranches, and the shares Portfolio Performance counts itself."
)
NO_COMPARISON = "Portfolio Performance provided no figures of its own to compare with."
NOTHING_TO_COMPARE = "Neither side holds any shares."

STEPS_HEADING = "After each transaction"
STEPS_INTRODUCTION = (
    (
        "All transactions with securities, the newest first. After each one, the shares of the tranches are "
        "compared with the shares booked so far, which are simply added and subtracted."
    ),
    "Within a day, incoming shares are booked first, then transfers, then outgoing shares.",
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
    "A fund that gains is taxed every year, even if you sell nothing. You pay the tax on a virtual gain, the "
    "Vorabpauschale. When you sell later, it is deducted from your gain, so that nothing is taxed twice."
)
LUMP_SUM_RULES = (
    ("Per share", "First price of the year \u00d7 70 % \u00d7 base rate; at most the gain of the year; less the "
     "distributions"),
    ("Shares", "Those held at the end of the year. Bought during the year, they count by twelfths"),
    ("Tax", "Vorabpauschale, less the tax-free part of the security type, \u00d7 26.375 %; more with church tax"),
)  # fmt: skip

TIMING_HEADING = "Base rates and timing"
TIMING_EXPLAINED = (
    "The virtual gain of a year is made in January of the next year. A bank in Germany takes the tax at once. With "
    "a bank abroad, you pay it a year later, with your tax return."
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
        "Choose the type of everything that is not an equity fund, for example a stock. This decides how much is "
        "tax-free.",
    ),
    (
        TAB_LOCATION,
        "Choose \u201c%s\u201d for every bank that is not in Germany. This decides when the tax is paid." % ABROAD,
    ),
    (TAB_TAX_RATE, "With church tax, choose another tax rate. In January, enter the new base rate if it is asked for."),
    (
        TAB_LOSS_POTS,
        "Enter the losses each bank had at the start, and losses that are not in this file, for example from box "
        "spreads. The gains and losses in the file are already counted.",
    ),
    (
        TAB_OBLIGATIONS,
        "See what you owe for each year, and enter how much of the exemption order was used for a security. You only "
        "need \u201c%s\u201d if another amount was taxed: enter it there, or \u201c%s\u201d if the tax office forgot "
        "it."
        % (DETAILS, ZERO),
    ),
    (
        TAB_PAYMENTS,
        "See what you owe and what you have paid, for each Vorabpauschale and each sale. Assign the payments that were "
        "not assigned automatically, see below.",
    ),
    (
        TAB_TRANCHES,
        "See your shares, purchase by purchase, and the tax that is still open for them. If shares were delivered from "
        "elsewhere, enter when they were bought.",
    ),
    (TAB_OPTIMIZER, "Find out which shares to sell when you need cash, with the least tax."),
    (TAB_CHECKS, "See what still needs your attention."),
)

ASSIGNING_HEADING = "How payments are assigned"
ASSIGNING = (
    (
        "Automatic",
        "The tax is booked with the security, and its note contains the word \u201cVorabpauschale\u201d, for example "
        "\u201cVorabpauschale 2024\u201d. The year is the one of the base rate.",
    ),
    ("Suggested", "The tax does not have this word, but its security, date and amount fit. Click \u201cAccept\u201d."),
    (
        "By hand",
        "Click \u201c%s\u201d next to any other payment, and choose what it was for. To correct it later, click "
        "\u201c%s\u201d." % (ASSIGN, CHANGE),
    ),
    (
        "With the tax return",
        "Book the payment to the tax office in Portfolio Performance. Then enter its reference at each bank it was "
        "for: under \u201c%s\u201d with the part that was for it, and under \u201c%s\u201d for the rest. The plugin "
        "\u201cAll Transactions\u201d shows the reference." % (OCCASIONS_HEADING, SALES_HEADING),
    ),
)

MARGIN_HEADING = "When a tax counts as paid"
# the figures are those of isAbout() in assignment.js; a test compares them
MARGIN_EXPLAINED = (
    "The prices of your bank can differ a little from those in Portfolio Performance, and so can the tax. A payment "
    "therefore does not have to match the calculated tax exactly."
)
MARGIN = (
    (
        "Allowed difference",
        "10 % of the calculated tax, or 1.00 in the currency of the file, whichever is more. The payment can be higher "
        "or lower by this much.",
    ),
    (
        "Examples",
        "A calculated tax of 40.00 EUR counts as paid if you paid 36.00 EUR to 44.00 EUR. For 5.00 EUR, it is 4.00 EUR "
        "to 6.00 EUR.",
    ),
    (
        "Outside of it",
        "The status is \u201canother amount was paid\u201d, and the tab \u201c%s\u201d lists it." % TAB_CHECKS,
    ),
    ("Several payments", "Their sum is compared with the tax."),
    ("Sales", "The same difference is allowed for the tax on a sale, and on a dividend or interest of a bank abroad."),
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
            "Entries that no longer match anything in the file: {count}",
            "Their transaction, security or year no longer exists.",
        ],
        "noCost": [
            "The cost of some shares is unknown",
            "They came from an account that did not hold them, or their currency has no exchange rate.",
        ],
        "noPrice": ["The value is unknown", "The security has no price, or its currency no exchange rate."],
        "before2018": [
            "Shares bought before 2018",
            "Other rules apply to funds bought before 2018, so the gain and the tax are wrong.",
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
        "noCash": "Enter above how much cash you need.",
        "taxed": "You cannot get this amount without paying tax. No other sale costs less.",
        "withoutTax": "At a tax rate of 0 % no tax is due. No other sale has a smaller gain that would be taxed.",
        "refund": (
            "No tax is due. The loss also reduces the tax on other gains of this year by {refund}. You get this back "
            "later, so it does not count as cash. No other sale reduces it more."
        ),
        # the losses are used up then, except for those on stocks
        "exempted": "No tax is due: the exemption order covers {exempted} of the gain.",
        "balanced": "No tax is due and no loss is left unused: gains and losses cancel each other out.",
        "atALoss": (
            "No tax is due, because the losses are larger than the gains. The unused loss reduces the tax on later "
            "gains. Every other sale leaves a larger unused loss."
        ),
        # follows a sale with a tax or with an exemption order if a loss is left all the same
        "stockLossLeft": "A loss on stocks is left unused, because it only reduces gains on stocks.",
        # follows one of these
        "rounded": "Rounding up to whole shares changes this a little.",
        "notEnough": (
            "All your shares together only bring {most} after tax. The figures show the sale of all of them."
        ),
        "leftOut": "Left out, because the price, the exchange rate or the cost is missing: {names}.",
    },
}
