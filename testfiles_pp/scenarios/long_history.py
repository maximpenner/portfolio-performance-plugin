"""Twelve years of a savings plan in two funds, with a change of bank in between."""

from decimal import Decimal
from typing import Iterator, List, Tuple

from writer import Story

FIRST_YEAR, LAST_YEAR = 2015, 2026
# the last month with a purchase
LAST_MONTH = (2026, 11)
# the day of the month on which the savings plan buys
PLAN_DAY = 5

# shares bought each month
OMEGA_SHARES = 2
SIGMA_SHARES = 3

# the old bank takes a fee for each purchase, the new one does not
OLD_BANK_FEE = "1.50"

# paid by Sigma for each share in the middle of each December
DIVIDEND = Decimal("0.90")
TAX_RATE = Decimal("0.26375")

Month = Tuple[int, int]


def months(first: Month, last: Month) -> Iterator[Month]:
    year, month = first
    while (year, month) <= last:
        yield year, month
        year, month = (year, month + 1) if month < 12 else (year + 1, 1)


def day_of(month: Month, day: int = PLAN_DAY) -> str:
    return "%04d-%02d-%02d" % (month[0], month[1], day)


def omega_price(month: Month) -> Decimal:
    """Rises by 0.50 a month, with a little up and down, and a bad 2022."""
    index = (month[0] - FIRST_YEAR) * 12 + month[1] - 1
    cents = 4000 + 50 * index + (0, 120, -80, 60, -140, 90)[index % 6] - {2022: 1000, 2023: 400}.get(month[0], 0)
    return Decimal(cents) / 100


def sigma_price(month: Month) -> Decimal:
    """Rises by 0.12 a month, with a little up and down, and a bad 2020 and 2022."""
    index = (month[0] - FIRST_YEAR) * 12 + month[1] - 1
    cents = 2500 + 12 * index + (0, 40, -30, 55, -20, 10)[index % 6] - {2020: 300, 2022: 400}.get(month[0], 0)
    return Decimal(cents) / 100


def story() -> Story:
    story = Story(
        "long_history.xml",
        "A long history",
        "A savings plan from 2015 to 2026 in an accumulating and a distributing fund: 2 and 3 shares "
        "on the 5th of each month. In January 2021 the bank is changed: one fund is transferred "
        "completely, the other in part. Three sales. Every position consists of many tranches.",
    )
    old = story.depot("Old Bank")
    new = story.depot("New Bank")
    omega = story.security("Omega World Fund (accumulating)", "XX0000000094")
    sigma = story.security("Sigma Dividend Fund (distributing)", "XX0000000102")

    # the months of the plan at the old and at the new bank
    at_old = list(months((2015, 1), (2020, 12)))
    at_new = list(months((2021, 2), LAST_MONTH))

    # what is booked on a day, to be put in order at the end: (day, order within the day, booking)
    events: List[Tuple[str, int, Tuple]] = []

    for month in months((FIRST_YEAR, 1), LAST_MONTH):
        events.append((day_of(month, 1), 0, ("deposit", 400)))

    for month in at_old:
        events.append((day_of(month), 1, ("buy", old, omega, OMEGA_SHARES, omega_price(month), OLD_BANK_FEE)))
        events.append((day_of(month), 2, ("buy", old, sigma, SIGMA_SHARES, sigma_price(month), OLD_BANK_FEE)))
    for month in at_new:
        events.append((day_of(month), 1, ("buy", new, omega, OMEGA_SHARES, omega_price(month), 0)))
        events.append((day_of(month), 2, ("buy", new, sigma, SIGMA_SHARES, sigma_price(month), 0)))

    # The change of bank. Omega: all 144 shares. Sigma: 150 of 216, the purchases of the first 50
    # months, January 2015 to February 2019.
    events.append(("2021-01-15", 1, ("transfer", old, new, omega, 144, omega_price((2021, 1)))))
    events.append(("2021-01-15", 2, ("transfer", old, new, sigma, 150, sigma_price((2021, 1)))))

    # Omega, new bank: the purchases of the first 15 months, January 2015 to March 2016
    events.append(("2022-06-20", 1, ("sell", new, omega, 30, omega_price((2022, 6)), 12)))
    # Sigma, new bank: the purchases of January to August 2015 and 1 share of September 2015
    events.append(("2024-03-20", 1, ("sell", new, sigma, 25, sigma_price((2024, 3)), 4)))
    # Sigma, old bank: the purchases of March to May 2019 and 1 share of June 2019
    events.append(("2025-09-22", 1, ("sell", old, sigma, 10, sigma_price((2025, 9)), 2)))

    # Sigma pays for the shares of both banks together
    sigma_held = {year: SIGMA_SHARES * 12 * (year - FIRST_YEAR + 1) for year in range(FIRST_YEAR, LAST_YEAR + 1)}
    # no purchase in January 2021 and none in December 2026
    for year in range(2021, LAST_YEAR + 1):
        sigma_held[year] -= SIGMA_SHARES
    sigma_held[LAST_YEAR] -= SIGMA_SHARES
    for year in range(2024, LAST_YEAR + 1):
        sigma_held[year] -= 25
    for year in range(2025, LAST_YEAR + 1):
        sigma_held[year] -= 10
    for year in range(FIRST_YEAR, LAST_YEAR + 1):
        events.append(("%d-12-15" % year, 1, ("dividend", sigma, sigma_held[year])))

    for day, _, event in sorted(events, key=lambda event: event[:2]):
        if event[0] == "deposit":
            story.deposit(day, event[1])
        elif event[0] == "buy":
            story.buy(day, event[1], event[2], event[3], event[4], fee=event[5])
        elif event[0] == "sell":
            story.sell(day, event[1], event[2], event[3], event[4], tax=event[5])
        elif event[0] == "transfer":
            story.transfer(day, event[1], event[2], event[3], event[4], event[5])
        else:
            gross = event[2] * DIVIDEND
            story.dividend(day, event[1], event[2], DIVIDEND, tax=(gross * TAX_RATE).quantize(Decimal("0.01")))

    # prices at the start and the end of each year, as taxes on funds need them
    for year in range(FIRST_YEAR, LAST_YEAR + 1):
        story.quote(omega, "%d-01-02" % year, omega_price((year, 1)) - Decimal("0.25"))
        story.quote(sigma, "%d-01-02" % year, sigma_price((year, 1)) - Decimal("0.10"))
        if year < LAST_YEAR:
            story.quote(omega, "%d-12-30" % year, omega_price((year, 12)) + Decimal("0.35"))
            story.quote(sigma, "%d-12-30" % year, sigma_price((year, 12)) + Decimal("0.15"))
    story.quote(omega, "2026-12-07", omega_price((2026, 12)))
    story.quote(sigma, "2026-12-07", sigma_price((2026, 12)))

    # ------------------------------------------------------ what is left

    # Omega: everything is at the new bank. Of what came from the old bank, April 2016 to
    # December 2020 is left.
    story.expect(
        new,
        omega,
        [(day_of(month), OMEGA_SHARES, omega_price(month)) for month in months((2016, 4), (2020, 12))]
        + [(day_of(month), OMEGA_SHARES, omega_price(month)) for month in at_new],
    )

    # Sigma at the new bank: of what came from the old bank, 2 shares of September 2015 and
    # October 2015 to February 2019 are left.
    story.expect(
        new,
        sigma,
        [(day_of((2015, 9)), 2, sigma_price((2015, 9)))]
        + [(day_of(month), SIGMA_SHARES, sigma_price(month)) for month in months((2015, 10), (2019, 2))]
        + [(day_of(month), SIGMA_SHARES, sigma_price(month)) for month in at_new],
    )

    # Sigma at the old bank: 2 shares of June 2019 and July 2019 to December 2020
    story.expect(
        old,
        sigma,
        [(day_of((2019, 6)), 2, sigma_price((2019, 6)))]
        + [(day_of(month), SIGMA_SHARES, sigma_price(month)) for month in months((2019, 7), (2020, 12))],
    )
    return story
