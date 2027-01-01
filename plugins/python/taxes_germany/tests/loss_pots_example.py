"""The example of docs/loss-pots.md as a file of Portfolio Performance: buys and sells at three banks.

``testfiles_pp/scenarios/loss_pots.py`` has the same for Portfolio Performance itself.
"""

from support import BUY, SELL, account, booking, document, portfolio, security

from builders import quotes
from parse import Document, TransactionKind

OMEGA = security("OMEGA", "Omega AG")
KAPPA = security("KAPPA", "Kappa AG")
LAMBDA = security("LAMBDA", "Lambda Equity Fund")
SIGMA = security(
    "SIGMA", "Sigma Equity Fund", prices=quotes(("2023-01-02", "100"), ("2023-12-29", "110"), ("2024-09-02", "120"))
)

CASH = account("A")
FIRST = portfolio("FIRST", CASH)
SECOND = portfolio("SECOND", account("B"))
ABROAD = portfolio("ABROAD", account("C"))


def trade(kind, when, shares, of, at, price):
    return booking(kind, when, str(shares), of, at, amount=str(shares * price))


BOOKINGS = (
    # ------------------------------------------------- a bank in Germany
    trade(BUY, "2022-03-01", 100, OMEGA, FIRST, 50),
    trade(SELL, "2022-06-01", 40, OMEGA, FIRST, 60),
    trade(BUY, "2022-09-01", 50, LAMBDA, FIRST, 100),
    trade(SELL, "2022-12-01", 20, LAMBDA, FIRST, 80),
    trade(BUY, "2023-01-16", 100, SIGMA, FIRST, 100),
    trade(SELL, "2023-02-01", 30, OMEGA, FIRST, 70),
    trade(SELL, "2023-05-02", 10, OMEGA, FIRST, 40),
    booking(TransactionKind.DIVIDEND, "2023-07-03", "20", OMEGA, amount="30", account=CASH),
    trade(SELL, "2023-10-02", 30, LAMBDA, FIRST, 120),
    trade(BUY, "2024-04-02", 20, KAPPA, FIRST, 50),
    trade(SELL, "2024-08-01", 20, KAPPA, FIRST, 30),
    trade(SELL, "2024-09-02", 100, SIGMA, FIRST, 120),
    trade(SELL, "2025-03-03", 20, OMEGA, FIRST, 90),
    trade(BUY, "2025-09-01", 10, OMEGA, FIRST, 95),
    trade(BUY, "2025-10-01", 5, OMEGA, FIRST, 98),
    # ------------------------------------------- another bank in Germany
    trade(BUY, "2024-05-02", 10, OMEGA, SECOND, 80),
    trade(SELL, "2024-10-01", 10, OMEGA, SECOND, 100),
    # ------------------------------------------------------ a bank abroad
    trade(BUY, "2023-03-01", 10, KAPPA, ABROAD, 60),
    trade(BUY, "2023-04-03", 10, LAMBDA, ABROAD, 110),
    trade(SELL, "2023-06-01", 10, KAPPA, ABROAD, 90),
    trade(SELL, "2023-11-02", 10, LAMBDA, ABROAD, 90),
    trade(BUY, "2024-02-01", 10, KAPPA, ABROAD, 40),
    trade(SELL, "2024-11-01", 10, KAPPA, ABROAD, 30),
    trade(BUY, "2025-02-03", 10, KAPPA, ABROAD, 30),
    trade(SELL, "2025-05-02", 10, KAPPA, ABROAD, 55),
)

# what is entered in the page
ENTERED = {
    "fundTypes": {"OMEGA": "company_share", "KAPPA": "company_share"},
    "abroad": {"ABROAD": True},
    "lossPots": {
        # what the bank had before the first transaction
        "2022/FIRST": {"company": 500, "other": 180},
        # from box spreads, which are not in the file
        "2023/FIRST": {"external": 520},
        # the bank certified the losses for the tax return: nothing is carried over
        "2025/FIRST": {"company": 0},
        "2023/ABROAD": {"external": 120},
        "2025/ABROAD": {"external": 200},
    },
}

# What comes out of it, worked out by hand. Of each bank the years: the losses at the start, the new ones of the
# year, those from elsewhere, what was used, what the losses leave to be taxed, and the losses at the end. The losses
# are always first those on company shares, then all others
YEARS = {
    "FIRST": {
        2022: (500, 180, 0, 280, 0, 400, 0, 0, 100, 460),
        2023: (100, 460, 100, 0, 520, 200, 850, 0, 0, 130),
        2024: (0, 130, 400, 0, 0, 0, 130, 1270, 400, 0),
        2025: (0, 0, 0, 0, 0, 0, 0, 800, 0, 0),
    },
    "SECOND": {
        2024: (0, 0, 0, 0, 0, 0, 0, 200, 0, 0),
        2025: (0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
    },
    "ABROAD": {
        2023: (0, 0, 0, 140, 120, 0, 260, 40, 0, 0),
        2024: (0, 0, 100, 0, 0, 0, 0, 0, 100, 0),
        2025: (100, 0, 0, 0, 200, 50, 200, 0, 50, 0),
    },
}


def example(today: str = "2025-12-31") -> Document:
    return document(BOOKINGS, today)
