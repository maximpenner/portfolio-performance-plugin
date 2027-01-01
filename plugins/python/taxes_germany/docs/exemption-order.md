# The exemption order in the plugin `taxes_germany`

How much of what a bank taxes is free of tax because of an exemption order
(Freistellungsauftrag), and where that is entered. The tab **Exemption Order** has the
amount of each bank and what is used of it; what it covers of each gain is in the tab
[Taxable Events](tax-payments.md#the-tab-taxable-events). The overview of the plugin is
[taxes-germany.md](taxes-germany.md).

## What it is

Income from capital is free of tax up to the saver's allowance: 1,000 EUR a year, and
2,000 for spouses
([section 20 (9) of the Income Tax Act](https://www.gesetze-im-internet.de/estg/__20.html)).
With an exemption order a customer tells a bank in Germany how much of it to use
([section 44a](https://www.gesetze-im-internet.de/estg/__44a.html)).

## How a bank uses it

A bank works in this order:

| Step | What the bank does | Tab |
|---|---|---|
| 1 | sets off the losses against the gains | [Loss Pots](loss-pots.md) |
| 2 | uses the exemption order on what the losses leave | **Exemption Order** |
| 3 | takes the tax on the rest | [Taxable Events](tax-payments.md) |

- **By date.** The order is used for everything the bank taxes in the year, one after the
  other, until nothing is left of it: each Vorabpauschale, dividend, interest and sale.
  What comes first within a day says [loss-pots.md](loss-pots.md#the-tab-loss-pots).
- **After the losses.** It covers only what the losses leave. A gain that the losses
  cover uses nothing of it.
- **A loss frees it again.** If a loss takes back what was taxed earlier in the year, the
  part of the order that covered it is free for the next gain. Tax that was taken on the
  rest comes back.
- **For one calendar year.** What is not used is gone at its end.
- **The Vorabpauschale uses the order of the next year.** Its virtual gain is made in the
  January after the year of the base rate, see
  [which year is which](vorabpauschale.md#which-year-is-which). The Vorabpauschale 2024
  uses the order of 2025, beside the sales of 2025.
- **Each bank in Germany has its own.** What one bank does not use is not there for
  another one. Those abroad have one together, see [a bank abroad](#a-bank-abroad).

```
exemption order of the year: 100                 taxable    losses    covered by the order    taxed
2 January   Vorabpauschale                          70.00     30.00                   40.00     0.00
2 June      sale with a gain                       100.00      0.00                   60.00    40.00
2 June      sale with a loss                       -90.00      0.00                  -50.00   -40.00
1 July      interest                                50.00      0.00                   50.00     0.00
the year                                                                 used 100.00   taxed    0.00
```

The loss of 90 takes back the 40 that were taxed, and frees 50 of the order. The interest
uses them again. The figures are tested: `tests/test_page_calculation.py`.

## A bank abroad

A bank abroad knows no exemption order. In the tax return, its place is taken by the part
of the allowance that the banks in Germany have not used, so that is what is entered.

All banks abroad are in one tax return. The amounts that are entered for them are added
up, and used for all of them together, in the order of the days. On the same day the
Vorabpauschale comes first, then dividends and interest, then the sales. It does not
matter at which of them the amount is entered.

Their losses are not added up: each securities account has its own, and they are set off
before the amount is used, see [loss-pots.md](loss-pots.md#a-bank-abroad).

## If the bank used another amount

The plugin calculates with the prices in Portfolio Performance (PP). A bank has its own,
so its Vorabpauschale is a little more or less, and so is what its order covered of it. A
bank can also tax in another order within a day.

- **A small rest counts as covered.** If the order covers a line except for a small rest,
  and no tax was paid or booked for it, no tax is due on the rest. The rest is small if
  the tax on it is at most a tenth of the tax without the order, or 1 in the currency of
  the file. That is the same difference as for a [payment](tax-payments.md#status).
  **Not used** can therefore differ a
  little from the statement of the bank, and a small tax that was really forgotten is not
  reported.
- **What the bank used for one line can be entered**, in the tab **Taxable Events**, column
  **Covered by exemption order**. That amount counts for this line, at most as far as it
  is taxed. The rest of the order is used for the other lines by date; what is entered for
  a later line is kept for it from the start.
- **More than the bank has.** What is entered for the lines counts as it is, also if it is
  more than the order of the bank, or if no order is entered for the bank at all. **Not
  used** is then below zero, and the tab **Checks** says by how much: *More of the
  exemption order used than the bank has*. Enter the amount of the bank, or change the
  lines. Of banks abroad the amounts of all of them are compared together.

## The tab Exemption Order

Each securities account has a section, in the order of every tab. Its line says how much
was used in the running year, and how much is not used. Open, it has a line for each year
since the first transaction, the latest on top. The next year has a line as soon as the
securities account holds something: the virtual gain of the Vorabpauschale of the running
year is made in the next January. A later year has one if a transaction is dated in it.

| Column | Shows |
|---|---|
| **Exemption order** | the field for the amount of the year. Empty, the bank has none |
| **Used** | what the order covers in the year: the sum of **Covered by exemption order** of the lines of this securities account in the tab **Taxable Events** |
| **Not used** | what is left of it, below zero if [more is entered for the lines](#if-the-bank-used-another-amount) than the bank has. Of banks abroad it is what is left of all their amounts together |

Below the securities accounts, set apart by a line, the section **All securities accounts**
adds them up: for each year the sum of the amounts that are entered, what is used of them
and what is not. Its line has the three sums of the running year. Nothing is entered
there. It shows at a glance whether the orders of a year are together more than the
allowance. Its column **Securities accounts in the sums** names the accounts for which an
amount is entered in the year, and those that used a part of one, in the order of every
tab.

The gains, what the losses cover of them and what is taxed are not listed here: they are
in the tab [Taxable Events](tax-payments.md#the-tab-taxable-events), line by line.

## What is not covered

What concerns the whole plugin is in
[taxes-germany.md](taxes-germany.md#what-is-not-covered).

- The exemption orders of all banks together must not be more than the allowance. The
  plugin does not check that.
- A bank can share one exemption order between several securities accounts, and between
  spouses. The plugin has one for each securities account in Germany.
- An order that was changed during the year: the amount at its end is entered.
- Interest and dividends that are not in the file use the order too. The amount that is
  left for the securities is entered then.
