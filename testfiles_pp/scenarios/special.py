"""Special cases: parts of a share, bookings of the same moment and day, deliveries, another currency."""

from decimal import Decimal

from writer import Story


def story() -> Story:
    story = Story(
        "tranches_special.xml",
        "Special cases",
        "Two securities accounts and three securities, 2019 to 2024. Parts of a share, two purchases "
        "at the same moment, a sale entered without a time on the day of a purchase, deliveries in "
        "and out, and a security in US dollars.",
    )
    a = story.depot("Depot A")
    b = story.depot("Depot B")
    epsilon = story.security("Epsilon Savings Fund", "XX0000000052")
    theta = story.security("Theta Industries", "XX0000000060")
    zeta = story.security("Zeta Inc.", "XX0000000078", currency="USD")

    story.deposit("2019-01-02", 5000)

    # ---------------------------------------------- Epsilon: parts of a share
    story.buy("2021-01-04", a, epsilon, "2.5", "40.00")
    story.buy("2021-02-01", a, epsilon, 2, "50.00")
    story.buy("2021-03-01", a, epsilon, "1.25", "80.00")
    # the same moment, two prices: two tranches, in the order in which they are entered;
    # 12.35 is paid for the first, as money has two decimals
    story.buy("2021-04-01", a, epsilon, "0.12345678", "100.00")
    story.buy("2021-04-01", a, epsilon, "1.6", "62.50")
    # the same moment, the same price: one tranche of 3
    story.buy("2021-05-03", a, epsilon, 1, "70.00")
    story.buy("2021-05-03", a, epsilon, 2, "70.00")
    # the 2.5 of January and 0.5 of the 2 of February
    story.sell("2022-06-01", a, epsilon, 3, "85.00")

    # --------------------------------- Theta: deliveries, and a day in disorder
    story.deliver_in("2019-07-01", a, theta, 10, "20.00")
    story.deliver_in("2020-07-01", a, theta, 5, "30.00")
    # the 10 of 2019 and 2 of the 5 of 2020
    story.deliver_out("2021-07-01", a, theta, 12, "35.00")
    # The sale has no time, the purchase of the same day has one. By the clock 8 shares would be
    # sold while only 3 are there. Within a day the purchase counts first: the 3 of 2020 and 5 of
    # the 6 bought that day are sold.
    story.sell("2022-08-15", a, theta, 8, "42.00")
    story.buy("2022-08-15", a, theta, 6, "40.00", at="10:15")
    story.buy("2023-08-15", a, theta, 2, "44.00")
    story.deliver_in("2024-01-10", a, theta, 3, "50.00")

    # ------------------------------------------------- Zeta: bought in dollars
    # 500 dollars at 0.90 euros are 450 euros, 45 for a share
    story.buy("2020-02-03", b, zeta, 10, "50.00", fee=10, rate="0.90")
    # 600 dollars at 0.80 are 480 euros, 48 for a share
    story.buy("2021-02-01", b, zeta, 10, "60.00", fee=10, rate="0.80")
    # 4 of the 10 of 2020
    story.sell("2022-02-01", b, zeta, 4, "70.00", fee=10, rate="0.90")
    # the 6 left of 2020 and 2 of the 10 of 2021
    story.transfer("2023-02-01", b, a, zeta, 8, "75.00")
    # 400 dollars at 0.92 are 368 euros, 73.60 for a share
    story.buy("2024-02-01", b, zeta, 5, "80.00", fee=10, rate="0.92")

    for day, epsilon_price, theta_price, zeta_price in (
        ("2021-12-30", "78.00", "37.00", "66.00"),
        ("2022-12-30", "81.00", "41.00", "72.00"),
        ("2023-12-29", "88.00", "46.00", "79.00"),
        ("2024-12-30", "93.00", "52.00", "85.00"),
        ("2025-12-30", "97.00", "55.00", "91.00"),
    ):
        story.quote(epsilon, day, epsilon_price)
        story.quote(theta, day, theta_price)
        story.quote(zeta, day, zeta_price)

    story.expect(
        a,
        epsilon,
        [
            ("2021-02-01", "1.5", 50),
            ("2021-03-01", "1.25", 80),
            ("2021-04-01", "0.12345678", Decimal("12.35") / Decimal("0.12345678")),
            ("2021-04-01", "1.6", "62.5"),
            ("2021-05-03", 3, 70),
        ],
    )
    story.expect(a, theta, [("2022-08-15", 1, 40), ("2023-08-15", 2, 44), ("2024-01-10", 3, 50)])
    # the prices are in euros: the currency in which the purchases were booked
    story.expect(a, zeta, [("2020-02-03", 6, 45), ("2021-02-01", 2, 48)])
    story.expect(b, zeta, [("2021-02-01", 8, 48), ("2024-02-01", 5, "73.6")])
    return story
