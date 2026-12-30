"""A file that cannot be: more shares are sold and transferred than the securities account holds."""

from writer import Story


def story() -> Story:
    story = Story(
        "impossible.xml",
        "More sold than held",
        "Two securities accounts and one security, 2020 to 2024. 15 shares are sold where 10 are held, "
        "and 6 are transferred where, by the bookings, fewer than none are left. The checks of a "
        "plugin must say so and not hide it.",
    )
    a = story.depot("Depot A")
    b = story.depot("Depot B")
    kappa = story.security("Kappa Fund", "XX0000000086")

    story.deposit("2020-01-02", 1000)

    # 1: 10 shares
    story.buy("2020-01-10", a, kappa, 10, "10.00")
    # 2: 15 sold, 5 more than there are. Booked: -5. No tranche is left.
    story.sell("2021-01-11", a, kappa, 15, "11.00")
    # 3: booked 3; the tranche of this purchase has 8
    story.buy("2022-01-10", a, kappa, 8, "12.00")
    # 4: booked in A: -3; the tranche has 2 left. B has 6, as booked.
    story.transfer("2023-01-10", a, b, kappa, 6, "13.00")
    # 5: nothing wrong in B
    story.buy("2024-01-10", b, kappa, 4, "14.00")

    for day, price in (("2024-12-30", "15.00"), ("2025-12-30", "16.00")):
        story.quote(kappa, day, price)

    story.expect(a, kappa, [("2022-01-10", 2, 12)])
    story.expect(b, kappa, [("2022-01-10", 6, 12), ("2024-01-10", 4, 14)])
    story.failing_steps = (2, 3, 4)
    story.failing_comparisons = (("Depot A", "Kappa Fund"),)
    return story
