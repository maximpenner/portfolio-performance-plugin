"""Buys and sells with gains and losses at three banks, for the loss pots of the plugin ``taxes_germany``.

``docs/loss-pots.md`` of the plugin explains this example, and its own tests
have the same trades, in ``tests/loss_pots_example.py``.
"""

from writer import Story


def story() -> Story:
    story = Story(
        "loss_pots.xml",
        "Gains and losses at three banks",
        "Two banks in Germany and one abroad, two stocks and two equity funds, 2022 to 2025. "
        "Sales with a gain and with a loss, a dividend and a Vorabpauschale: which losses lower which gains, what "
        "is carried into the next year, and what losses from elsewhere cover.",
    )
    first = story.depot("First Bank")
    second = story.depot("Second Bank")
    abroad = story.depot("Bank Abroad")
    omega = story.security("Omega AG", "XX0000000110")
    kappa = story.security("Kappa AG", "XX0000000128")
    lamda = story.security("Lambda Equity Fund", "XX0000000136")
    sigma = story.security("Sigma Equity Fund", "XX0000000144")

    story.deposit("2022-01-03", 20000)

    # ------------------------------------------------ First Bank, in Germany
    story.buy("2022-03-01", first, omega, 100, 50)
    # a gain of 400 on company shares
    story.sell("2022-06-01", first, omega, 40, 60)
    story.buy("2022-09-01", first, lamda, 50, 100)
    # a loss of 400 on a fund, of which 70 % count
    story.sell("2022-12-01", first, lamda, 20, 80)

    story.buy("2023-01-16", first, sigma, 100, 100)
    # a gain of 600 and a loss of 100 on company shares
    story.sell("2023-02-01", first, omega, 30, 70)
    story.sell("2023-05-02", first, omega, 10, 40)
    # 30 for the 20 shares that are left
    story.dividend("2023-07-03", omega, 20, "1.50")
    # a gain of 600 on a fund, of which 70 % count
    story.sell("2023-10-02", first, lamda, 30, 120)

    # the Vorabpauschale of 2023, 1.785 for each share of Sigma, is taxed in January 2024
    story.buy("2024-04-02", first, kappa, 20, 50)
    # a loss of 400 on company shares, which lowers no gain of a fund
    story.sell("2024-08-01", first, kappa, 20, 30)
    # a gain of 2,000 on a fund, less the Vorabpauschale
    story.sell("2024-09-02", first, sigma, 100, 120)

    # a gain of 800 on company shares
    story.sell("2025-03-03", first, omega, 20, 90)
    # these stay
    story.buy("2025-09-01", first, omega, 10, 95)
    story.buy("2025-10-01", first, omega, 5, 98)

    # ----------------------------------------------- Second Bank, in Germany
    # a gain of 200 on company shares: the losses at the first bank do not lower it
    story.buy("2024-05-02", second, omega, 10, 80)
    story.sell("2024-10-01", second, omega, 10, 100)

    # ----------------------------------------------------------- Bank Abroad
    story.buy("2023-03-01", abroad, kappa, 10, 60)
    story.buy("2023-04-03", abroad, lamda, 10, 110)
    # a gain of 300 on company shares, a loss of 200 on a fund, of which 70 % count
    story.sell("2023-06-01", abroad, kappa, 10, 90)
    story.sell("2023-11-02", abroad, lamda, 10, 90)
    # a loss of 100 on company shares
    story.buy("2024-02-01", abroad, kappa, 10, 40)
    story.sell("2024-11-01", abroad, kappa, 10, 30)
    # a gain of 250 on them
    story.buy("2025-02-03", abroad, kappa, 10, 30)
    story.sell("2025-05-02", abroad, kappa, 10, 55)

    # the prices the Vorabpauschale of 2023 needs, and the last ones
    story.quote(sigma, "2023-01-02", 100)
    story.quote(sigma, "2023-12-29", 110)
    story.quote(omega, "2025-12-30", 110)

    # ---------------------------------------------------- what is entered
    story.enter_company_share(omega, kappa)
    story.enter_abroad(abroad)
    # what the bank had before the first transaction
    story.enter_losses(first, 2022, company_at_start=500, other_at_start=180)
    # from box spreads, which are not in the file
    story.enter_losses(first, 2023, external=520)
    # the bank certified the losses for the tax return: nothing is carried over
    story.enter_losses(first, 2025, company_at_start=0)
    story.enter_losses(abroad, 2023, external=120)
    story.enter_losses(abroad, 2025, external=200)

    # ------------------------------------------------------ what is left
    story.expect(first, omega, [("2025-09-01", 10, 95), ("2025-10-01", 5, 98)])

    # The year; the losses at its start; the new ones from the sales; the losses from elsewhere; what was used;
    # what the losses leave to be taxed; the losses at its end. Always first those on company shares, then
    # all others.
    story.expect_losses(
        first,
        (2022, 500, 180, 0, 280, 0, 400, 0, 0, 100, 460),
        (2023, 100, 460, 100, 0, 520, 200, 850, 0, 0, 130),
        (2024, 0, 130, 400, 0, 0, 0, 130, 1270, 400, 0),
        (2025, 0, 0, 0, 0, 0, 0, 0, 800, 0, 0),
    )
    story.expect_losses(second, (2024, 0, 0, 0, 0, 0, 0, 0, 200, 0, 0), (2025, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0))
    # with the tax return
    story.expect_losses(
        abroad,
        (2023, 0, 0, 0, 140, 120, 0, 260, 40, 0, 0),
        (2024, 0, 0, 100, 0, 0, 0, 0, 0, 100, 0),
        (2025, 100, 0, 0, 0, 200, 50, 200, 0, 50, 0),
    )
    return story
