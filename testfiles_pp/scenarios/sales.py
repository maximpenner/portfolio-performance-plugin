"""Gains and losses from sales at two banks in Germany and two abroad, for the plugin ``taxes_germany``.

A bank in Germany takes the tax with each sale. With a bank abroad it is paid
with the tax return, made in the next year. Every bank has loss pots of its
own, in Germany and abroad. ``docs/loss-pots.md`` of the plugin has the rules, and
``docs/tax-payments.md`` how the tax on a sale is paid.
"""

from writer import Story


def story() -> Story:
    story = Story(
        "sales.xml",
        "Sales in Germany and abroad",
        "Two banks in Germany and two abroad, three stocks and two equity funds, 2023 to 2026: a gain before a loss "
        "and a loss before a gain, losses that are carried over, fees, a stock in US dollars, sales around the end "
        "of a year, and losses at one bank with gains at another. With the payments for them: tax that comes back, "
        "instalments, an advance payment, and a tax return with other taxes in it.",
    )
    german_a = story.depot("German Bank A")
    german_b = story.depot("German Bank B")
    foreign_a = story.depot("Foreign Bank A")
    foreign_b = story.depot("Foreign Bank B")
    alpha = story.security("Alpha AG", "XX0000000151")
    beta = story.security("Beta AG", "XX0000000169")
    gamma = story.security("Gamma Corp", "XX0000000177", currency="USD")
    delta = story.security("Delta Equity Fund", "XX0000000185")
    epsilon = story.security("Epsilon Equity Fund", "XX0000000193")

    story.deposit("2023-01-02", 50000)

    # --------------------------------------------------------- German Bank A
    # 51 for a share, with the fee
    story.buy("2023-01-10", german_a, alpha, 100, 50, fee=100)
    # a gain first: 2,800 - 20 - 2,040 = 740, taxed at once: a flat tax of 185.00 and a surcharge of 10.17
    story.sell("2023-03-15", german_a, alpha, 40, 70, fee=20, tax="195.17")
    story.buy("2023-05-02", german_a, epsilon, 50, 100)
    # then a loss: 840 - 1,020 = -180; tax comes back
    story.sell("2023-06-20", german_a, alpha, 20, 42)
    # a loss of 400 on a fund, of which 70 % count: -280. It lowers the gain on the stock too
    story.sell("2023-09-01", german_a, epsilon, 50, 92)

    story.buy("2024-02-01", german_a, beta, 30, 100)
    story.buy("2024-03-01", german_a, epsilon, 20, 100)
    # a loss of 600 on a stock
    story.sell("2024-04-10", german_a, beta, 30, 80)
    # a gain of 800 on a fund, 560 count: the loss on the stock does not lower it
    story.sell("2024-08-01", german_a, epsilon, 20, 140, tax="147.70")

    story.buy("2025-01-15", german_a, alpha, 40, 90)
    # 40 of the first purchase, 40 x (100 - 51) = 1,960, and 20 of the second, 20 x (100 - 90) = 200. The 600 of the
    # year before are set off: 1,560 are taxed
    story.sell("2025-03-10", german_a, alpha, 60, 100, tax="411.45")
    # 40 for the 20 shares that are left; it belongs to the account with the most shares, which is this one
    story.dividend("2025-05-02", alpha, 20, 2, tax="10.55")

    # a loss of 600 with no gain to lower: it is carried over, and lowers nothing at the other banks
    story.sell("2026-06-01", german_a, alpha, 20, 60)
    # these stay
    story.buy("2026-07-01", german_a, alpha, 10, 62)
    story.buy("2026-08-03", german_a, alpha, 5, 65)

    # --------------------------------------------------------- German Bank B
    # a loss of 200 first, then a gain of 360: only 160 are taxed
    story.buy("2023-02-01", german_b, alpha, 10, 60)
    story.sell("2023-04-03", german_b, alpha, 10, 40)
    story.buy("2023-05-02", german_b, alpha, 10, 45)
    story.sell("2023-08-01", german_b, alpha, 10, 81, tax="42.20")

    story.buy("2024-01-15", german_b, delta, 50, 100)
    story.buy("2024-02-01", german_b, beta, 10, 100)
    # a gain of 800, taxed in full: the loss on the same stock is at German Bank A
    story.sell("2024-05-15", german_b, beta, 10, 180, tax="211.00")

    # The Vorabpauschale of 2024 is taxed in January 2025: 100 x 2.29 % x 70 % = 1.603 for a share, 80.15 for all. It is
    # deducted here, 6,500 - 5,000 - 80.15 = 1,419.85, so both together are 1,500, of which 1,050 count
    story.sell("2025-09-01", german_b, delta, 50, 130, tax="262.14")

    story.buy("2026-02-02", german_b, beta, 10, 100)
    story.buy("2026-03-02", german_b, epsilon, 10, 100)
    # a loss of 400 on a fund, 280 count
    story.sell("2026-04-01", german_b, epsilon, 10, 60)
    # a gain of 400 on a stock at the end of the year: 120 are left, taxed at once
    story.sell("2026-12-28", german_b, beta, 10, 140, tax="31.65")

    # -------------------------------------------------------- Foreign Bank A
    # 1,800 EUR, and 1,760 EUR come back: the price rose, but the dollar fell. A loss of 40
    story.buy("2023-02-01", foreign_a, gamma, 20, 100, rate="0.90")
    story.sell("2023-10-02", foreign_a, gamma, 20, 110, rate="0.80")
    # a gain of 400 on a fund, 280 count, in the last days of 2023: it belongs into the tax return for 2023
    story.buy("2023-03-01", foreign_a, epsilon, 10, 100)
    story.sell("2023-12-29", foreign_a, epsilon, 10, 140)

    # a gain of 240 in the first days of 2024: into the one for 2024. The loss of 40 from 2023 lowers it; the later
    # loss at the other bank does not
    story.buy("2023-11-01", foreign_a, alpha, 10, 60)
    story.sell("2024-01-02", foreign_a, alpha, 10, 84)

    # a gain of 620
    story.buy("2025-02-03", foreign_a, alpha, 10, 95)
    story.sell("2025-07-01", foreign_a, alpha, 10, 157)

    # a loss of 340
    story.buy("2026-02-16", foreign_a, beta, 10, 130)
    story.sell("2026-03-16", foreign_a, beta, 10, 96)

    # -------------------------------------------------------- Foreign Bank B
    # a loss of 400
    story.buy("2024-03-01", foreign_b, beta, 20, 120)
    story.sell("2024-11-15", foreign_b, beta, 20, 100)

    story.buy("2025-01-15", foreign_b, delta, 20, 120)
    # a loss of 200 on a fund, 140 count
    story.buy("2025-03-03", foreign_b, epsilon, 10, 110)
    story.sell("2025-10-01", foreign_b, epsilon, 10, 90)

    # a gain of 500 in EUR: 2,200 - 1,700
    story.buy("2026-01-15", foreign_b, gamma, 10, 200, rate="0.85")
    story.sell("2026-09-01", foreign_b, gamma, 10, 250, rate="0.88")
    # A gain of 560 with the Vorabpauschale of 2025, which belongs into the same tax return, the one for 2026: together
    # 392 count
    story.sell("2026-10-01", foreign_b, delta, 20, 148)

    # --------------------------------------------------- paid and refunded
    # German Bank A: both losses of 2023 bring back tax of the gain in March, 47.47 and 73.85, in one refund
    story.refund_tax("2023-09-04", "121.32")
    # the tax return for 2023, in two instalments
    story.pay_tax("2024-07-01", 40)
    story.pay_tax("2024-08-01", "33.85")
    # German Bank B: the Vorabpauschale of 2024, 80.15 x 70 % x 26.375 %. Only suggested, because it says nothing
    story.pay_tax("2025-01-15", "14.80", delta)
    # the ones for 2024 and 2025, with other taxes in it. Many book such a payment as a withdrawal
    story.withdraw("2026-08-03", 500)
    # The one for 2025 also brings back a part of what German Bank A took in that year: its exemption order was not
    # used
    story.refund_tax("2026-08-20", "52.75")
    # in advance for 2026
    story.pay_tax("2026-12-10", 60)

    # what the Vorabpauschale needs: the prices at the start and at the end of a year
    story.quote(delta, "2024-01-02", 100)
    story.quote(delta, "2024-12-30", 120)
    story.quote(delta, "2025-01-02", 120)
    story.quote(delta, "2025-12-30", 150)

    # ---------------------------------------------------- what is entered
    story.enter_company_share(alpha, beta, gamma)
    story.enter_abroad(foreign_a, foreign_b)

    story.enter_payment("2023-09-04", (german_a, "2023-06-20", "-47.47"), (german_a, "2023-09-01", "-73.85"))
    story.enter_payment("2024-07-01", (foreign_a, "2023-12-29", 40))
    story.enter_payment("2024-08-01", (foreign_a, "2023-12-29", "33.85"))
    story.enter_payment("2026-08-03", (foreign_a, "2024-01-02", "52.75"), (foreign_a, "2025-07-01", "163.52"))
    story.enter_payment("2026-08-20", (german_a, "2025-03-10", "-52.75"))
    story.enter_payment("2026-12-10", (foreign_b, "2026-10-01", 60))
    # The exemption order that the bank did not use is in it: 200 of the 1,560 of the sale are covered, which
    # brings back 52.75 of its tax
    story.enter_order(german_a, 2025, 200)

    # ------------------------------------------------------ what is left
    story.expect(german_a, alpha, [("2026-07-01", 10, 62), ("2026-08-03", 5, 65)])

    # The year; the losses at its start; the new ones from the sales; the losses from elsewhere; what was used;
    # what the losses leave to be taxed; the losses at its end. Always first those on company shares, then
    # all others.
    story.expect_losses(
        german_a,
        (2023, 0, 0, 180, 280, 0, 180, 280, 280, 0, 0),
        (2024, 0, 0, 600, 0, 0, 0, 0, 560, 600, 0),
        (2025, 600, 0, 0, 0, 0, 600, 0, 1600, 0, 0),
        (2026, 0, 0, 600, 0, 0, 0, 0, 0, 600, 0),
    )
    story.expect_losses(
        german_b,
        (2023, 0, 0, 200, 0, 0, 200, 0, 160, 0, 0),
        (2024, 0, 0, 0, 0, 0, 0, 0, 800, 0, 0),
        # 993.895 and the 56.11 that count of the Vorabpauschale of 2024
        (2025, 0, 0, 0, 0, 0, 0, 0, "1050.005", 0, 0),
        (2026, 0, 0, 0, 280, 0, 0, 280, 120, 0, 0),
    )
    # With the tax return, paid in the year after. A bank abroad has its own losses as well. 2024: 240 less the 40
    # of 2023. 2025: nothing lowers the 620
    story.expect_losses(
        foreign_a,
        (2023, 0, 0, 40, 0, 0, 0, 0, 280, 40, 0),
        (2024, 40, 0, 0, 0, 0, 40, 0, 200, 0, 0),
        (2025, 0, 0, 0, 0, 0, 0, 0, 620, 0, 0),
        # carried over: it lowers nothing at the other bank
        (2026, 0, 0, 340, 0, 0, 0, 0, 0, 340, 0),
    )
    # 2026: the 29.75 that count of the Vorabpauschale of 2025, 500 and 362.25, less the 400 and the 140
    story.expect_losses(
        foreign_b,
        (2024, 0, 0, 400, 0, 0, 0, 0, 0, 400, 0),
        (2025, 400, 0, 0, 140, 0, 0, 0, 0, 400, 140),
        (2026, 400, 140, 0, 0, 0, 400, 140, 352, 0, 0),
    )

    # The sale; the tax on it; what is paid; what is still open; how it stands. A loss owes nothing: it lowers the tax
    # on what comes after it, or brings back what was taken before in the same year
    story.expect_taxes(
        german_a,
        ("2023-03-15", "195.17", "195.17", 0, "paid"),
        ("2023-06-20", "-47.47", "-47.47", 0, "paid"),
        ("2023-09-01", "-73.85", "-73.85", 0, "paid"),
        ("2024-04-10", 0, 0, 0, "nothing"),
        ("2024-08-01", "147.70", "147.70", 0, "paid"),
        # 411.45 were taken, and 52.75 came back
        ("2025-03-10", "358.70", "358.70", 0, "paid"),
        ("2026-06-01", 0, 0, 0, "nothing"),
    )
    story.expect_taxes(
        german_b,
        ("2023-04-03", 0, 0, 0, "nothing"),
        ("2023-08-01", "42.20", "42.20", 0, "paid"),
        ("2024-05-15", 211, 211, 0, "paid"),
        ("2025-09-01", "262.14", "262.14", 0, "paid"),
        ("2026-04-01", 0, 0, 0, "nothing"),
        ("2026-12-28", "31.65", "31.65", 0, "paid"),
    )
    # In a tax return the losses come first. 2023: the loss is one on stocks and does not lower the 280 of the fund.
    # 2024: 240 less that loss. 2025: the whole 620
    story.expect_taxes(
        foreign_a,
        ("2023-10-02", 0, 0, 0, "nothing"),
        ("2023-12-29", "73.85", "73.85", 0, "paid"),
        ("2024-01-02", "52.75", "52.75", 0, "paid"),
        ("2025-07-01", "163.52", "163.52", 0, "paid"),
        ("2026-03-16", 0, 0, 0, "nothing"),
    )
    # 2026: the losses of this bank cover the Vorabpauschale of 2025, the 500, and 10.25 of the 362.25 of the fund
    story.expect_taxes(
        foreign_b,
        ("2024-11-15", 0, 0, 0, "nothing"),
        ("2025-10-01", 0, 0, 0, "nothing"),
        ("2026-09-01", 0, 0, 0, "nothing"),
        ("2026-10-01", "92.84", 60, "32.84", "pending"),
    )
    return story
