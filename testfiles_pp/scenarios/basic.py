"""One securities account: purchases at different prices, a partial sale, a full sale and a new start."""

from writer import Story


def story() -> Story:
    story = Story(
        "tranches_basic.xml",
        "Purchases and sales",
        "One securities account and two securities, 2018 to 2024. Purchases at different prices, a sale "
        "that takes one purchase completely and a part of the next, and a security that is sold "
        "completely and bought again.",
    )
    depot = story.depot("Depot A")
    alpha = story.security("Alpha Equity Fund", "XX0000000011")
    beta = story.security("Beta Bond Fund", "XX0000000029")

    story.deposit("2018-01-02", 5000)

    # Alpha: three purchases, a sale across the first two, one more purchase
    story.buy("2018-03-15", depot, alpha, 10, "100.00", fee=5)
    story.buy("2019-06-17", depot, alpha, 5, "120.00", fee=5)
    story.buy("2020-09-21", depot, alpha, 8, "90.00", fee=5)
    # the 10 of 2018 and 2 of the 5 of 2019
    story.sell("2021-11-15", depot, alpha, 12, "150.00", fee=5, tax=20)
    story.buy("2023-02-13", depot, alpha, 4, "130.00")

    # Beta: sold completely in 2020, nothing of the first two purchases is left
    story.buy("2018-05-14", depot, beta, 20, "50.00")
    story.buy("2019-05-13", depot, beta, 20, "52.00")
    story.sell("2020-03-16", depot, beta, 40, "45.00")
    story.buy("2021-04-12", depot, beta, 30, "48.00")
    story.buy("2022-04-11", depot, beta, 10, "47.50")
    # 5 of the 30 of 2021
    story.sell("2024-07-15", depot, beta, 5, "49.00")

    for day, alpha_price, beta_price in (
        ("2018-12-28", "96.00", "50.50"),
        ("2019-12-30", "118.00", "53.00"),
        ("2020-12-30", "104.00", "46.50"),
        ("2021-12-30", "152.00", "48.50"),
        ("2022-12-30", "125.00", "46.00"),
        ("2023-12-29", "138.00", "48.00"),
        ("2024-12-30", "149.00", "49.50"),
        ("2025-12-30", "161.00", "50.00"),
    ):
        story.quote(alpha, day, alpha_price)
        story.quote(beta, day, beta_price)

    story.expect(depot, alpha, [("2019-06-17", 3, 120), ("2020-09-21", 8, 90), ("2023-02-13", 4, 130)])
    story.expect(depot, beta, [("2021-04-12", 25, 48), ("2022-04-11", 10, "47.5")])
    return story
