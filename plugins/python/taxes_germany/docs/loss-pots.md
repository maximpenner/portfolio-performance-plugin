# The loss pots in the plugin `taxes_germany`

A bank does not tax every gain on its own: it first sets off the losses, and keeps
those that are left for later gains. Where it keeps them is called a loss pot. This
document says how the plugin calculates them, what has to be entered, and what the tab
**Loss Pots** shows.

An exemption order is something else. It covers what the losses leave of a gain, and is
described in [vorabpauschale.md](vorabpauschale.md#the-exemption-order).

The figures are an approximation from the data in Portfolio Performance (PP),
not tax advice. The overview of the plugin is [taxes-germany.md](taxes-germany.md).

## The two pots

| Pot | Losses on | Lower the tax on |
|---|---|---|
| **Stock losses** | stocks, which are shares of companies | gains on stocks, and on nothing else |
| **Other losses** | everything else, for example funds, bonds and options, box spreads too | every gain and income: funds, stocks, dividends, interest, distributions, the Vorabpauschale |

- What a security is, is chosen in the tab **Security Type**.
- A dividend is no gain on the stock: **Stock losses** do not lower the tax on it.
- Of a fund only the part that is taxed counts, of a loss as well: a loss of 400 on an
  equity fund is one of 280.

This is the rule of
[section 20 (6) of the Income Tax Act](https://www.gesetze-im-internet.de/estg/__20.html).
The Federal Constitutional Court decided on 17 November 2026 (2 BvL 3/21) that a pot of
their own for stocks violates the constitution. It still applies until there is a new
rule, at the latest until 31 December 2027.

## What is set off

| What | With | Amount |
|---|---|---|
| Sale of a stock | **Stock losses**, then **Other losses** | the [gain or loss](vorabpauschale.md#the-sale). A loss is added to **Stock losses** |
| Sale of anything else | **Other losses** | the gain or loss, without the tax-free part of a fund |
| Vorabpauschale, on the first working day of the next year | **Other losses** | what [counts](vorabpauschale.md#what-counts) of it, without the tax-free part |
| Dividend, distribution | **Other losses** | before taxes and fees, without the tax-free part of a fund |
| Interest | **Other losses** | before taxes and fees. Interest that is charged is no loss for the tax |
| External losses | **Other losses** | what was [entered](#what-is-entered), at the end of the year |

- Dividends and interest belong to the securities account that uses the cash account they
  were booked in. If several use it, a dividend belongs to the one with the most shares,
  and interest to the first one.
- What cannot be calculated does not count, for example a dividend in a currency without
  exchange rate. **Details** in the tab shows it without an amount. A Vorabpauschale that
  cannot be calculated is not listed there: the tab **Vorabpauschale** says so.

### A bank in Germany

Each securities account in Germany counts as a bank of its own, with its own pots
([section 43a (3) of the Income Tax Act](https://www.gesetze-im-internet.de/estg/__43a.html)):

- A calendar year is one whole. A loss also lowers what was taxed earlier in the same
  year, and the bank pays the tax on that back.
- What is left at the end of a year is carried into the next one. It lowers nothing in
  the years before.

### Banks abroad

A bank abroad takes no German tax. The losses are set off with the tax return, which is
one for all of these banks: a loss at one of them also lowers the gains at the others.
All losses of the year come first, whatever their day, so no tax has to come back. The
order is

1. the losses of the year, those on stocks first;
2. **Stock losses** carried over from the years before;
3. **Other losses** carried over.

What is left at the end of a year is divided among the securities accounts abroad, so
that each has pots of its own. Each uses its own losses first, and what the others need
besides comes from what is left of all, in proportion. Together this is always what the
tax return leaves.

## What is entered

| Field | Enter | If it is empty |
|---|---|---|
| **Stock losses at the start**, **Other losses at the start**, first year | the losses the bank had before the first transaction in the file. PP cannot know them, but the bank does | 0 |
| the same in a later year | the losses the bank started with, only if they are not those that were carried over | what the year before left. The field shows it in gray |
| **External losses**, any year | losses of the year that are not in the file, for example from box spreads. The amount is above zero | 0 |

Another amount than the one carried over is right in these cases:

- **After a loss certificate**: 0. If the customer asks for it until 15 December, the
  bank certifies the losses for the tax return, and starts the next year with an empty
  pot. That is possible for one of the pots or for both.
- **After a move of all securities to another bank**, if the losses were taken along: 0
  at the old bank, and at the new one what was taken along.

The tax office states the losses that are carried over in one amount for all banks abroad.
With several of them, it is entered at one, and 0 at the others.

**External losses** count at the end of the year, as **Other losses**. They first bring
back the tax of the year, on funds as on stocks, and what is left of them is carried
over.

- They must not be in the file as well: a sale with a loss would count twice.
- Losses made at one bank do not lower the tax of another one by themselves; that takes
  the tax return
  ([section 32d (4) of the Income Tax Act](https://www.gesetze-im-internet.de/estg/__32d.html)).
  To calculate with it, enter them at the bank with the gains. This also holds for
  losses made abroad. What the plugin shows as tax that comes back is then paid by the
  tax office, a year later.

## The tab Loss Pots

**What to enter**, on top, explains the fields. Below it each securities account has a
section, by name as in every tab. Its line says what is left in both pots now, and whether
the bank is abroad. Open, it has a line for each year since the first booking, the latest
on top:

| Column | Shows |
|---|---|
| **Stock losses at the start**, **Other losses at the start** | the losses the year begins with |
| **Gains on stocks** | all gains and losses on stocks, added up |
| **Other gains and income** | all others, without the external losses |
| **External losses** | what was entered |
| **Tax without exemption order** | the tax on what the losses leave of all gains and income |
| **Stock losses at the end**, **Other losses at the end** | the losses that are carried into the next year |

With several [banks abroad](#banks-abroad), the tax of the tax return is the sum of theirs.
The losses of a year lower its gains in the order of their days, so an early gain has less
tax than a later one, whichever bank made the loss. On the same day the Vorabpauschale
comes first, in the order of the accounts in the file; then dividends and interest, then
the sales, both by their time and then in the order of the file. So another name changes
no tax.

**Details** lists everything that was taxed in the year, in the order in which it is set
off, with both pots after each step. With several banks abroad it leaves out the pots,
because a step can use the losses of another bank:

| Column | Above zero | Below zero |
|---|---|---|
| **Loss pots** | a loss was added | losses were used |
| **Tax without exemption order** | the tax on what the losses leave | tax that comes back, because of a loss |

The losses also count in other tabs:

| Tab | Where |
|---|---|
| **Tax Payments** | the tax owed for each [sale](tax-payments.md#sales-and-income) is the one of **Details**, and whether it was paid is said there |
| **Vorabpauschale** | what they cover of a Vorabpauschale is in the column **Losses**: no tax is owed on it |
| **Sale Optimizer** | the best sale uses what is left of them, and can bring back what was taxed in this year |
| **Tranches** | nowhere: **Tax if sold now** is the tax on the gain of the shares alone |

## Example

`testfiles_pp/loss_pots.xml` is this example as a file for PP, and the figures are
tested: `tests/test_loss_pots.py`. Omega AG and Kappa AG are stocks, Lambda and Sigma
are equity funds.

**First Bank, in Germany.** Its losses at the start were entered: 500 and 180.

```
                                      taxable    stocks     other       tax

2022   start                                     500.00    180.00
       1 June    40 Omega, +400        400.00    100.00    180.00      0.00
       1 Dec.    20 Lambda, -400      -280.00    100.00    460.00      0.00

2023   start                                     100.00    460.00
       1 Feb.    30 Omega, +600        600.00      0.00      0.00     10.55
       2 May     10 Omega, -100       -100.00      0.00     60.00    -10.55
       3 July    dividend of Omega      30.00      0.00     30.00      0.00
       2 Oct.    30 Lambda, +600       420.00      0.00      0.00    102.86
       31 Dec.   box spreads          -520.00      0.00    130.00   -102.86

2024   start                                       0.00    130.00
       2 Jan.    Vorabpauschale        124.95      0.00      5.05      0.00
       1 Aug.    20 Kappa, -400       -400.00    400.00      5.05      0.00
       2 Sept.   100 Sigma, +1,821.50 1275.05    400.00      0.00    334.96

2025   start, entered                              0.00      0.00
       3 March   20 Omega, +800        800.00      0.00      0.00    211.00
```

- **1 February 2023**: the gain of 600 uses 100 of the stock losses and 460 of the other
  losses. The 40 that are left are taxed: 40 x 26.375 % = 10.55.
- **2 May 2023**: the loss of 100 lowers this gain to 500. After 100 of stock losses, 400
  of the other losses are enough: 60 of them are free again, and the tax of 10.55 comes
  back.
- **31 December 2023**: 520 of losses from box spreads were entered. 390 were taxed in
  October, 420 - 30. Their tax comes back, and 520 - 390 = 130 are carried over. So the
  box spreads save 520 x 26.375 % = 137.15 of tax: 102.86 in 2023 and 34.29 in 2024.
- **1 August 2024**: the loss on Kappa is one on a stock. It does not lower the tax on
  the fund that is sold in September.
- **2025**: the bank certified the 400 at the end of 2024, so 0 was entered as stock
  losses at the start. Otherwise the tax on Omega would be half of it, 105.50.

**Second Bank, in Germany**, sold 10 Omega with a gain of 200 in October 2024 and took
52.75 of tax, although First Bank had a loss of 400 on stocks: each bank knows only its
own. This is what the certificate is for. With it, the tax return for 2024 sets off
both, and the 52.75 come back.

**Bank Abroad, with the tax return.** The box spreads, 120 and 200, were entered. The
losses of the year come first:

```
                                      taxable    stocks     other       tax

2023   10 Kappa, +300                  300.00
       10 Lambda, -200                -140.00
       box spreads                    -120.00      0.00      0.00     10.55

2024   10 Kappa, -100                 -100.00    100.00      0.00      0.00

2025   10 Kappa, +250                  250.00
       box spreads                    -200.00     50.00      0.00      0.00
```

In 2025 the box spreads lower the gain to 50, and only then 50 of the 100 of stock losses
are used. A bank in Germany would use all of the stock losses first, and carry over 50 of
the box spreads instead.

## What is not covered

What concerns the whole plugin is in
[taxes-germany.md](taxes-germany.md#what-is-not-covered).

- The tax in this tab is higher than what the bank took if the customer gave it an
  exemption order. How much of it was used for a dividend, for interest or for a sale is
  not entered anywhere. For a sale the tax that is owed with it can be entered in the tab
  [Tax Payments](tax-payments.md#sales-and-income).
- A bank has one pair of pots for all securities accounts of a person, and one for both
  spouses if they gave it a joint exemption order. The plugin has one for each securities
  account. What one of two such accounts has left in its pots at the end of a year can be
  moved by hand: as external losses of the other one, and as 0 at the start of its own
  next year.
- The tax return for the banks abroad does not set off losses against gains of the banks
  in Germany by itself, see [above](#what-is-entered).
- Accrued interest paid with the purchase of a bond. It lowers other gains at once; here
  it is a part of the cost.
- Interest on a cash account that no securities account uses is left out.
- Nothing of the years before 2009 is counted: other rules held then.

## What it was compared with

- A worked example of the Federal Ministry of Finance: losses at two banks that are set
  off with the tax return (no. 119). It is a unit test.
- The formula of [pp-steuerschaetzer](https://github.com/inazr/pp-steuerschaetzer): the
  same tax and the same pots in 3,000 years of a bank made up by chance.

It has not been compared with the statements of a bank.

## Sources

- Income Tax Act: [section 20 (6)](https://www.gesetze-im-internet.de/estg/__20.html)
  which losses lower which gains,
  [section 43a (3)](https://www.gesetze-im-internet.de/estg/__43a.html) what a bank does,
  [section 32d (4)](https://www.gesetze-im-internet.de/estg/__32d.html) the tax return.
  The first two name the decision of the court.
- The letter of the Federal Ministry of Finance about capital income
  [of 14 May 2025](https://datenbank.nwb.de/Dokument/1069375/): no. 118 and 119 the tax
  return, no. 212 tax that comes back within the year, no. 228 and 229 stocks, no. 233
  to 235 the next year, the loss certificate and the move to another bank
