"""Three securities accounts: partial and full transfers, there and back, and two in a row on one day."""

from writer import Story


def story() -> Story:
    story = Story(
        "tranches_transfers.xml",
        "Transfers between securities accounts",
        "Three securities accounts and two securities, 2017 to 2025. A partial transfer that splits a "
        "purchase, the rest of it later, a transfer into an account that holds older and newer shares "
        "of its own, a transfer back, and shares that pass through an account on one day.",
    )
    a = story.depot("Depot A")
    b = story.depot("Depot B")
    c = story.depot("Depot C")
    gamma = story.security("Gamma World ETF", "XX0000000037")
    delta = story.security("Delta Tech ETF", "XX0000000045")

    story.deposit("2017-01-02", 5000)

    # ------------------------------------------------------------ Gamma
    story.buy("2017-02-01", a, gamma, 10, "40.00")
    story.buy("2018-02-01", a, gamma, 10, "50.00")
    story.buy("2018-08-01", b, gamma, 6, "55.00")
    story.buy("2019-02-01", a, gamma, 10, "60.00")
    story.buy("2020-08-03", b, gamma, 4, "70.00")
    # the 10 of 2017 and 5 of the 10 of February 2018; in B they are older than what B bought itself
    story.transfer("2021-03-01", a, b, gamma, 15, "75.00")
    # the other 5 of February 2018: in B they are one tranche of 10 again
    story.transfer("2022-03-01", a, b, gamma, 5, "78.00")
    # from B: the 10 of 2017 and 2 of February 2018
    story.sell("2023-05-02", b, gamma, 12, "80.00")
    # back to A: the 8 left of February 2018 and 2 of the 6 that B bought in August 2018
    story.transfer("2024-06-03", b, a, gamma, 10, "88.00")
    story.buy("2025-01-15", a, gamma, 3, "95.00")

    # ------------------------------------------------------------ Delta
    story.buy("2019-04-01", a, delta, 20, "25.00")
    story.buy("2020-04-01", a, delta, 20, "30.00")
    story.buy("2021-04-01", c, delta, 5, "35.00")
    # One day, no time of day: 30 from A to B, and 12 of them on to C. The second step is entered
    # first, as it can happen with entries made by hand.
    story.transfer("2022-10-04", b, c, delta, 12, "38.00")
    story.transfer("2022-10-04", a, b, delta, 30, "38.00")
    # from C: the 12 that came through B, bought 2019, and 2 of the 5 of 2021
    story.sell("2023-11-01", c, delta, 14, "40.00")
    story.buy("2024-02-01", c, delta, 7, "45.00")
    story.buy("2024-09-02", a, delta, 6, "50.00")

    for day, gamma_price, delta_price in (
        ("2019-12-30", "66.00", "29.00"),
        ("2020-12-30", "72.00", "33.00"),
        ("2021-12-30", "77.00", "37.00"),
        ("2022-12-30", "74.00", "36.00"),
        ("2023-12-29", "84.00", "42.00"),
        ("2024-12-30", "93.00", "51.00"),
        ("2025-12-30", "99.00", "55.00"),
    ):
        story.quote(gamma, day, gamma_price)
        story.quote(delta, day, delta_price)

    story.expect(
        a, gamma, [("2018-02-01", 8, 50), ("2018-08-01", 2, 55), ("2019-02-01", 10, 60), ("2025-01-15", 3, 95)]
    )
    story.expect(b, gamma, [("2018-08-01", 4, 55), ("2020-08-03", 4, 70)])
    story.expect(a, delta, [("2020-04-01", 10, 30), ("2024-09-02", 6, 50)])
    story.expect(b, delta, [("2019-04-01", 8, 25), ("2020-04-01", 10, 30)])
    story.expect(c, delta, [("2021-04-01", 3, 35), ("2024-02-01", 7, 45)])
    return story
