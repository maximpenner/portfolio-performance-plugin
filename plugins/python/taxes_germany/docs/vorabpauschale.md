# The Vorabpauschale in the plugin `taxes_germany`

The *Vorabpauschale* is a yearly German tax on investment funds that keep
their income instead of distributing it. When the shares are sold, the gain is
smaller by what was taxed before. This document says how the plugin calculates
both, which years belong to it, and what the tabs **Security Type**, **Location**,
**Tax Rate** and **Vorabpauschale** show.

The figures are an approximation from the data in Portfolio Performance (PP),
not tax advice. The overview of the plugin is [taxes-germany.md](taxes-germany.md).

## The rule

[Section 18 of the Investment Tax Act](https://www.gesetze-im-internet.de/invstg_2018/__18.html),
per share of a fund and calendar year:

```
base income      = first price of the year x 70 % x base rate of the year
gain             = last price of the year - first price of the year + distributions of the year
Vorabpauschale   = the smaller of base income and gain, less the distributions; never below zero
```

- It is owed for the shares held at the end of the year, by the securities
  account that holds them then.
- Shares bought during the year count with one twelfth less for each full
  month before the month of the purchase: bought in March, 10/12.
- There is none if the fund did not gain in the year, if its distributions
  are at least as high as the base income, or if the base rate is not above
  zero.
- It is taxed in the next year, see [below](#which-year-is-which).

The base rate is published by the Federal Ministry of Finance at the start of each
year:

| Year | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|
| Base rate | 0.87 % | 0.52 % | 0.07 % | −0.45 % | −0.05 % | 2.55 % | 2.29 % | 2.53 % | 3.20 % |

The one of a later year is entered in the tab [Tax Rate](#the-tab-tax-rate).

The tax on it:

```
taxable = Vorabpauschale x (1 - tax-free part of the security type)
tax     = (taxable - losses - exemption order) x tax rate
```

- The **tax-free part**
  ([section 20 of the Investment Tax Act](https://www.gesetze-im-internet.de/invstg_2018/__20.html))
  is 30 % for equity funds, 15 % for mixed funds, 60 % for real estate funds, 80 % for
  foreign real estate funds and nothing for other funds.
- Which **losses** there are says [loss-pots.md](loss-pots.md). They come first.
- How much of an **exemption order** was used is
  [entered for each security](#the-exemption-order).
- The **tax rate** is 26.375 %: the flat tax of 25 % plus the solidarity surcharge of
  5.5 % of it. With church tax it is [another one](#the-tab-tax-rate).

## Which year is which

The tax is paid later than the fund gains. In 2023 the base rate is above zero,
and the fund gains. The virtual gain is made in January 2024. A bank abroad takes
no tax, so the virtual gain belongs into the tax return for 2024, and the tax is
paid in 2025:

| | Bank abroad | Bank in Germany |
|---|---|---|
| base rate and actual gain of | 2023 | 2023 |
| shares held at the end of | 2023 | 2023 |
| virtual gain on | 2 January 2024 | 2 January 2024 |
| losses and exemption order of | 2024 | 2024 |
| tax is paid in | 2025, with the tax return for 2024 | January 2024, taken by the bank |

- The virtual gain is made on the first working day of the year: the
  Vorabpauschale counts as received on it. A Saturday is not counted as a working
  day: for 2020 the ministry names 4 January 2021.
- A Vorabpauschale is named after the year of its base rate. "Vorabpauschale
  2023" is the one of this table, in the plugin as in the notes of the banks.
- The tax return for a year is made after it, so its tax is usually paid in the
  next one. If it is paid later, only the day of the payment is another one.
- A sale deducts the Vorabpauschale of every year whose virtual gain was made before
  it: for a sale in 2024 those with a base rate up to the one of 2023. This does not
  depend on when the tax is paid.

## The sale

[Section 19 of the Investment Tax Act](https://www.gesetze-im-internet.de/invstg_2018/__19.html)
and [section 20 (4) of the Income Tax Act](https://www.gesetze-im-internet.de/estg/__20.html):

```
gain    = proceeds - fees of the sale - cost with the fees of the purchase - Vorabpauschale of all years
taxable = gain x (1 - tax-free part of the security type)
tax     = (taxable - losses - exemption order) x tax rate
```

- What is deducted is the full Vorabpauschale, not the tax that was paid for it.
  The tax-free part is taken off after the deduction.
- It is the Vorabpauschale of the shares that are sold, which are the oldest
  ones, with the base rate of every year before the one of the sale. There is
  none for the year of the sale, because the shares are not held at its end.
- The deduction can turn a gain into a loss. A loss brings back tax of the same year or
  is kept for later gains, see [loss-pots.md](loss-pots.md).
- What was taxed of a past sale is in the tab
  [Loss Pots](loss-pots.md#the-tab-loss-pots), under **Details** of its year.

## What counts

A sale deducts a Vorabpauschale only as far as it was taxed before. Its window in
the tab [Vorabpauschale](#the-tab-vorabpauschale) therefore has a field with what
counts. It is the calculated amount until another one is entered:

| What happened | What to enter | What the sale deducts |
|---|---|---|
| the bank took the tax, or it was paid with the tax return | nothing | the calculated amount |
| losses or an exemption order covered it, so no tax was paid | nothing here: losses are entered in the tab [Loss Pots](loss-pots.md), and the exemption order has [a field of its own](#the-exemption-order) | the calculated amount: it counts in full |
| the tax office left it out, or set it to zero | **Zero** | nothing |
| the tax office used another amount | this amount | this amount |

**Zero** can be entered for any Vorabpauschale. It does not save the tax, it
moves it to the sale: what was not taxed is not deducted there, and the gain is
larger by the same amount.

### A bank abroad

A bank abroad takes no German tax. The Vorabpauschale belongs into the tax
return, in the form KAP-INV, and its tax is paid with it, see
[tax-payments.md](tax-payments.md#paid-with-the-tax-return). Two things are
different then:

- **What counts.** The Vorabpauschale lowers the gain of a sale only as far as
  it was recorded in the tax assessment (letter of the ministry of 21 May 2019,
  no. 19.8). Whoever sells has to show that it was declared, or that all income
  from capital of that year was below the allowance (no. 19.9). If the tax office
  left it out, **Zero** is what fits this.
- **A move to a bank in Germany.** That bank must not deduct the
  Vorabpauschale of the years abroad (no. 19.7). It takes too much tax at the
  sale, and the tax return gets it back. The plugin deducts it in full all the
  same, in the tab **Loss Pots** and in the **Sale Optimizer**: the tax they show
  is the one after the tax return.

## The exemption order

Income from capital is free of tax up to the saver's allowance: 1,000 EUR a year, and
2,000 for spouses
([section 20 (9) of the Income Tax Act](https://www.gesetze-im-internet.de/estg/__20.html)).
With an exemption order a customer tells a bank in Germany how much of it to use
([section 44a](https://www.gesetze-im-internet.de/estg/__44a.html)). The bank uses it for
everything it taxes, until nothing is left: a Vorabpauschale, dividends, interest, sales.

How much of it was used for a Vorabpauschale says the statement of the bank. It is entered
in the tab [Vorabpauschale](#the-tab-vorabpauschale), for each security in each
securities account and year:

- It covers what the losses leave of this one Vorabpauschale, and no tax is due on that
  part. If more is entered than the losses leave, the rest does nothing.
- What a sale deducts stays the same: the whole Vorabpauschale.
- The order is the one for the year of the virtual gain. For the Vorabpauschale 2024 that
  is 2025.

A bank abroad knows no exemption order. Its place in the tax return is taken by the part
of the allowance that the banks in Germany have not used, so that is what is entered.

The [Sale Optimizer](sale-optimizer.md#what-can-be-entered) has a field of its own for the
order of this year. It needs the whole amount, to know what is left for a sale.

## Example

An equity fund. The figures are tested: `tests/test_worked_example.py`.

**2023.** The price goes from 95 to 110. Bank P buys 100 shares for 100 each in
March, and 50 shares for 108 each in September.

```
base income per share     95 x 70 % x 2.55 %          =    1.69575
gain per share            110 - 95                    =   15
Vorabpauschale            1.69575 x 100 x 10/12       =  141.3125    first tranche
                          1.69575 x  50 x  4/12       =   28.2625    second tranche
together                                                 169.5750    written as 169.58
taxable                   169.575 x 70 %              =  118.70
tax                       118.70 x 26.375 %           =   31.31
```

In January 2024 the bank takes 31.31. The tranches share it like the
Vorabpauschale: 26.09 and 5.22. If 50 of an exemption order were used for it, the
tax would be (118.70 - 50) x 26.375 % = 18.12.

**2024.** In June 60 shares move to bank Q. The oldest go first, so they are 60
of the 100 shares of the first tranche, and take 60 % along of what these carry:

```
                          Vorabpauschale 2023      tax paid
60 shares, bank Q                       84.79         15.65
40 shares, bank P                       56.53         10.44
50 shares, bank P                       28.26          5.22
```

The price goes from 110 to 130. All shares were bought before 2024 and count for
12 months, each at the bank that holds it on 31 December:

```
base income per share     110 x 70 % x 2.29 %         =    1.7633
bank Q                    1.7633 x 60                 =  105.80      tax 19.53
bank P                    1.7633 x 90                 =  158.70      tax 29.30
```

**2025.** Bank Q sells 30 shares for 140 each. The Vorabpauschale of 2024 was not
taxed there, so it was set to zero:

```
proceeds                  30 x 140                    =  4200.00
cost                      30 x 100                    = -3000.00
Vorabpauschale 2023       84.79 x 30/60               =   -42.39
gain                                                     1157.61
taxable                   1157.61 x 70 %              =   810.32
tax                       810.32 x 26.375 %           =   213.72
```

If the Vorabpauschale of 2024 had been taxed, another 52.90 would be deducted: a
gain of 1,104.71 and a tax of 203.96. The 9.76 more are the tax that was not
paid for these 30 shares in January 2025, half of 19.53.

**The tax that is still open.** In January 2025 bank P took its 29.30, but no payment
is known for the 19.53 of bank Q, and nothing was entered for it. On 1 June 2025, with a
last price of 140, the tab **Tranches** shows for the shares that are held:

```
                          still open      expected for 2025
40 shares, bank P               0.00                  17.00
50 shares, bank P               0.00                  21.25
30 shares, bank Q               9.77                  12.75
```

- **Still open**: 30 of the 60 shares are left, so half of the 19.53. The other half
  belongs to the shares that were sold.
- **Expected**: as if the year ended with the last price. 130 x 70 % x 2.53 % = 2.3023
  per share, so 92.09 for 40 shares, and 92.09 x 70 % x 26.375 % = 17.00.

## The tab Security Type

The tab lists every security that was ever held or paid something, with its type. This is
the only place where it is chosen, and it counts for every year and in every tab.

PP does not know the type, so every security is an equity fund until another type is
chosen, also a stock: then 30 % of its gains is free of tax, and it has a Vorabpauschale.
The plugin cannot tell that a type is wrong.

| Type | Tax-free part | Vorabpauschale | A loss goes into the pot |
|---|---|---|---|
| Equity fund | 30 % | yes | **Other losses** |
| Mixed fund | 15 % | yes | **Other losses** |
| Real estate fund | 60 % | yes | **Other losses** |
| Foreign real estate fund | 80 % | yes | **Other losses** |
| Other fund | none | yes | **Other losses** |
| Stock | none | no | **Stock losses** |
| Other security, for example a bond | none | no | **Other losses** |

## The tab Location

The tab says where the bank of each securities account is. A bank counts as one in
Germany until **abroad** is chosen. That decides when the tax is paid: in the January
of the virtual gain, or a year later with the tax return.

## The tab Tax Rate

**Tax rate in %** is the one every tab calculates with, for all years: 26.375 until
another one is entered. The buttons enter this rate, those with church tax, and 0 for no
tax. Church tax lowers the flat tax
([section 32d (1) of the Income Tax Act](https://www.gesetze-im-internet.de/estg/__32d.html)):

```
church tax                      8 %                     9 %
flat tax                        25 % / (1 + 25 % x 8 %) 25 % / (1 + 25 % x 9 %)
                                = 24.5098 %             = 24.4499 %
with 5.5 % and the church tax   24.5098 % x 1.135       24.4499 % x 1.145
                                = 27.8186 %             = 27.9951 %
```

**Base rate of** a year **in %** is there only for a year whose base rate the plugin does
not know. Without it nothing can be calculated for this year. It can be entered as soon as
the ministry has published it, and counts when the plugin is opened the next time.

## The tab Vorabpauschale

What is owed on the Vorabpauschale: for each year, each securities account and each
security. What was paid of it is in the tab **Tax Payments**.

Each year at whose end securities were held has a section, the latest on top. They are
closed at first, so their lines are the overview:

- the year of the base rate, and what follows from it: when the virtual gain is made, when
  a bank in Germany takes the tax, and when it is paid with a bank abroad; or that there is
  no virtual gain. This text stays the same when something is entered: only the sums behind
  it change;
- the Vorabpauschale, what exemption orders cover of it, and the tax owed, each over all
  securities accounts;
- whether the base rate was not above zero or is not known yet, or the year is not over;
- how many securities are to be checked.

A click on the line opens the year. In it, each securities account has a section of its
own, with the same sums and how many of its securities are to be checked. Open, that one
says when the tax is paid, and lists every security it held at the end of the year:

| Column | Shows |
|---|---|
| **Vorabpauschale** | the virtual gain: what [counts](#what-counts) of it |
| **Taxable** | the same without the tax-free part of the security type |
| **Losses** | the part of it that the losses in the [loss pots](loss-pots.md) cover: no tax is due on it |
| **Exemption order** | the part of the rest that an [exemption order](#the-exemption-order) covers. Each security has a field for it |
| **Tax owed** | the tax on what is left |
| **Status** | how the tax stands, see below |
| **Remark** | a field for a note of your own, see [tax-payments.md](tax-payments.md#remarks) |

- When the tax is paid depends on where the bank is, and not on how much is owed.
- The last line has the sums of the securities account, and a remark on it as a whole.
- What [counts](#what-counts) is entered for each security on its own, in
  **Details**. Once something was entered, the last line has the button
  **Reset all**: the calculated amounts count again for all securities of this
  securities account in that year.
- A security that is no fund is listed only if a tax payment was assigned to it.
- What cannot be calculated is left out of the sums. Where nothing else is in a sum, a
  dash stands in its place.
- The year that is not over is calculated as if it ended today.

**Details** opens the window of a security in that year: the shares, when the virtual
gain is made and its tax is paid, the field for what counts, and the calculation step by
step. Each step has its rule, the rule with the figures of the year, and the result.

| Status | Meaning |
|---|---|
| paid | about the calculated tax was paid: a tenth more or less, or 1 in the currency of the file |
| another amount was paid | the difference is larger |
| open | a tax is due, and no payment is known |
| not due yet | the same, before the tax has to be paid: a bank in Germany takes it until the end of January, and with a bank abroad it is paid in the next year |
| no tax due | there is no Vorabpauschale, or losses or an exemption order cover it |
| set to zero | it was entered that it does not count |
| cannot be calculated | a price, its exchange rate or the base rate is missing, whatever was paid. A sale deducts nothing until an amount is entered |
| year not over | calculated as if the year ended today |
| no fund | there is no Vorabpauschale on this security. Only the window of a tranche says so, in the tab **Tranches** |

To be checked are the securities whose tax is open, whose Vorabpauschale cannot be
calculated, or for which another amount was paid. The year and the securities account say
how many of them there are.

## Where the figures come from

| Figure | Source |
|---|---|
| Shares at the end of a year, and when they were bought | the transactions of the securities account, see [tranches.md](tranches.md) |
| First price of a year | the first price PP has in January; without one, the last price of the December before |
| Last price of a year | the last price PP has in December; in the running year, the latest price, also one that is not in the history yet |
| Distributions per share | the dividends booked for the security in the year, before taxes and fees, divided by the shares of the booking. What several cash accounts booked within ten days is one payment: its amounts are divided by the shares of all of them, and it belongs to the year of the first booking |
| Cost, proceeds | the booked amounts. A purchase contains its fees and taxes, a sale does not |
| Other currencies | converted to the base currency of the file with PP's exchange rate of the day, or of the last day before |

Nothing is rounded before it is shown, except the amounts of a security in a
year: the ministry rounds them too, after the multiplication with the shares
(no. 18.4). The amounts of a year are the sums of these.

## What is not covered

What concerns the whole plugin is in
[taxes-germany.md](taxes-germany.md#what-is-not-covered).

- The bank uses the redemption prices reported by the fund; PP's prices are
  usually exchange prices. Results differ by a few cents.
- A bank that does not know when shares were bought calculates the
  Vorabpauschale for the whole year (no. 18.9). This amount can be entered.
- A dividend without a number of shares, or in a currency without exchange
  rates, cannot be counted. The window behind **Details** says so.
- Two different payments of a fund on the same day count as one, for the shares of both
  bookings together: the distribution per share is then too low. They can be booked as
  one in PP.
- The distributions are those booked in the file. The law counts all that
  the fund paid in the year, also what it paid before the first shares were
  bought. Such a payment is not in the file: the Vorabpauschale of the year
  of the first purchase is then too high.
- A fund that was launched during the year. Its first price would count (no. 18.7), but
  PP does not say that a fund is new. There is no price at the start of the year, so
  the amount has to be entered.
- A share split is right if PP converted the transactions and the historical
  quotes, which its wizard does unless this is unchecked there.
- The exemption orders of all banks together must not be more than the allowance, and what
  is entered for the securities of a bank not more than its order. The plugin does not
  check that.
- The base rate of a new year is not looked up. It is entered in the tab
  [Tax Rate](#the-tab-tax-rate), for each file, until it is in
  `calculating/lump_sum/rules.py`.

## What it was compared with

Published examples, which are unit tests (`tests/test_lump_sum.py`):

- the example of the Federal Ministry of Finance (letter of 21 May 2019, no. 18.3 and
  18.11): 0.50 for a year, 0.25 for shares bought in July;
- five cases in the [guide of Union Investment](https://cdn.dam.union-investment.de/644752_Steuerleitfaden_2024.pdf),
  and the bill it shows, 225.265 shares at a first price of 372.67: Vorabpauschale
  1,498.50, taxable 1,048.95, tax 276.66;
- the leaflets of [DJE](https://www.fundresearch.de/steuern/umgang-mit-der-vorabpauschale-bei-dje.php)
  and [Deutsche Bank](https://www.deutsche-bank.de/pfb/data/docs/ser-investmentsteuerreformgesetzes-infoblatt.pdf).

Other programs. The formulas of the first five gave the same amounts as the plugin in
100,000 cases made up by chance; the others were only read:

- [pull request 6415 of PP](https://github.com/portfolio-performance/portfolio/pull/6415),
  [pp-steuerschaetzer](https://github.com/inazr/pp-steuerschaetzer),
  [pyfifovap](https://github.com/nspo/pyfifovap),
  [pinvest](https://github.com/cmeyke/pinvest),
  [vorabpauschale-zinseszins-rechner-dach](https://github.com/DACHDigitalwerk/vorabpauschale-zinseszins-rechner-dach);
- [portfolio-performance-vorabpauschale](https://github.com/MelleD/portfolio-performance-vorabpauschale),
  [vorabpauschale](https://github.com/MStrecke/vorabpauschale),
  [depotdoktor](https://github.com/mirkandeniz-ai/depotdoktor),
  [steuerreport](https://github.com/Stefan951-alt/steuerreport),
  [investor-tax-helper](https://github.com/agrawalmrigank/investor-tax-helper): the same
  formula.

Where others show another amount:

- The pull request prefers the last price of the year before for the base income. The law
  says the first one of the year, and the bill above was calculated with it.
- The [calculator of zinsen-berechnen.de](https://m.zinsen-berechnen.de/anlagerechner-fondssparen/vorabpauschale-teilfreistellung.php)
  takes the months before the purchase off the base income. By section 18 (2) of the
  Investment Tax Act they are taken off the Vorabpauschale, which is what is left after
  the distributions.

## Sources

- Investment Tax Act:
  [section 18](https://www.gesetze-im-internet.de/invstg_2018/__18.html) Vorabpauschale,
  [section 19](https://www.gesetze-im-internet.de/invstg_2018/__19.html) gain of a sale,
  [section 20](https://www.gesetze-im-internet.de/invstg_2018/__20.html) tax-free part
- Income Tax Act: [section 20](https://www.gesetze-im-internet.de/estg/__20.html), costs
  of purchase and sale, exchange rates, first in, first out, the allowance;
  [section 44a](https://www.gesetze-im-internet.de/estg/__44a.html) the exemption order;
  [section 32d (1)](https://www.gesetze-im-internet.de/estg/__32d.html) the tax rate
- The letter of the Federal Ministry of Finance about the Investment Tax Act
  [of 21 May 2019](https://www.bzst.de/SharedDocs/BMF/DE/Downloads/bmf_schreiben_20190521_InvStG_18_anwendungsfragen.pdf?__blob=publicationFile&v=1),
  whose numbers are named above, with its changes
  [of 29 April 2021](https://www.bzst.de/SharedDocs/BMF/DE/Downloads/bmf_schreiben_20210429_InvStG_18_anwendung.pdf?__blob=publicationFile&v=2)
  and [of 5 September 2023](https://www.bzst.de/SharedDocs/BMF/DE/Downloads/bmf_schreiben_20230905_InvStG_18_anwendung.pdf?__blob=publicationFile&v=2)
- The tax return: [help of ELSTER for 2025](https://www.elster.de/eportal/helpGlobal?themaGlobal=help_est_ufa_10_2025),
  form KAP-INV, lines 9 to 13 and 53
- The day it counts as received: letter of the Federal Ministry of Finance
  [of 29 January 2020](https://www.bvl-verband.de/fileadmin/steuerpolitik/bmf-schreiben/2020/2020-01-29-basiszins-zur-berechnung-der-vorabpauschale.pdf_jsessionid_5FDAC63EDFF38A2A3FE928CB0B85B730.delivery1-replication.pdf)
- Base rates: letters of the Federal Ministry of Finance, for example
  [for 2025](https://datenbank.nwb.de/Dokument/1044744/) and
  [for 2026](https://datenbank.nwb.de/Dokument/1086144/); an
  [overview by Haufe](https://www.haufe.de/steuern/finanzverwaltung/18-abs-4-invstg-basiszins-zur-berechnung-der-vorabpauschale_164_481896.html)
