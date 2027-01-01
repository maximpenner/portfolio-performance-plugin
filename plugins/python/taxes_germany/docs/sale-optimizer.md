# The Sale Optimizer in the plugin `taxes_germany`

The tab **Sale Optimizer** answers one question: a certain amount of cash is
needed, so which shares of a securities account should be sold? Nothing is
booked in Portfolio Performance (PP). The overview of the plugin is
[taxes-germany.md](taxes-germany.md).

## The best sale

Two things cannot be chosen:

- **Which tranche is sold.** The oldest shares of a security are always sold
  first, see [tranches.md](tranches.md#the-order). A newer tranche is touched only
  when every older one is sold completely. What can be chosen is only how many
  shares of each security are sold.
- **The tax.** The gain of a share is its price, less its cost with the fees of the
  purchase, less its Vorabpauschale. The part that is free of tax for this type of
  security does not count, of a loss either. A loss on a stock lowers only the tax on
  gains on stocks; any other loss lowers the tax on every gain. These losses count:
  - those of the sale itself;
  - those that are left in the [loss pots](loss-pots.md) of the bank.

  What is left of the [exemption order](exemption-order.md) of this year
  covers gains after that. What the bank taxed in this year counts too: a loss of the sale
  lowers the tax on it. What comes back this way is never counted as cash: it is paid
  later, abroad with the tax return.

Of all sales that leave the cash after tax, the best one is

1. the one with the least tax; if several cost none, the one that brings back the most tax
   of this year;
2. among those: the one that leaves the smallest losses unused. Such a loss lowers no
   tax now. It can only be kept for later gains, which can take years, so no loss
   is made that is not needed, and as much as possible of those in the pots is used.
   The same holds for the exemption order: what is left of it is gone at the end of the
   year.

If some securities have a gain and others a loss, both can often be mixed so
that gain and loss cancel each other out: no tax is due, and no loss is left.

```
A: 10 shares bought at 200    B: 10 shares bought at 50    both are at 100 now, nothing is free of tax

600 needed:    2 of A    sold for 200    gain 2 x (100 - 200) = -200
               4 of B    sold for 400    gain 4 x (100 -  50) = +200
               sold for 600    gain 0    tax 0    no loss left
```

If A is a stock and B a fund, the loss on A does not lower the tax on B. The best
sale is then 6 of A: no tax, and a loss of 600 that can be kept for later gains on
stocks.

Always taking the shares with the smallest gain first is not enough, because
a loss can stand behind a gain:

```
A: 1 share bought at 10, then 10 at 200    B: 10 shares bought at 90    both are at 100 now

300 needed:    3 of B                      gain +30                   tax is due
               2 of A and 1 of B           gain +90 - 100 + 10 = 0    no tax: the best sale
```

If tax cannot be avoided, what counts is how much a share pays out after it, so
the larger gain can be the better one:

```
A: 10 shares bought at 50, no fund    B: 10 shares bought at 40, equity fund    both are at 100 now, tax rate 25 %

10 of A    gain 500    taxable 500                tax 125    pays out 875
10 of B    gain 600    taxable 600 x 70 % = 420   tax 105    pays out 895
```

What is left in the pots and of the exemption order decides as well:

```
A: 10 shares of a stock bought at 50    B: 10 shares bought at 80, no fund    both are at 100 now, tax rate 25 %

190 needed, both pots are empty                     2 of B    gain  40    tax 10
200 needed, 100 of stock losses are left            2 of A    gain 100    tax  0    the losses are used up
200 needed, 100 of the exemption order are left     2 of A    gain 100    tax  0    the order is used up
```

And so does what was taxed in this year:

```
A: 10 shares bought at 200    B: 10 shares bought at 100    both are at 100 now, nothing is free of tax, tax rate 25 %

100 needed, nothing was taxed yet    1 of B    gain    0    tax 0    no loss is made
100 needed, 1000 were taxed          1 of A    gain -100    tax 0    25 of the tax on the 1000 come back
```

## What can be entered

- **Securities account**: the shares are sold out of this one only.
- **Cash needed**: what is to be left after tax, in the base currency of the
  file.
- **Market change**: a slider from -80 % to +80 %. It changes the last known
  price of every security, to try out a fall or a rise of the whole market.
- **Whole shares only**: pressed, the best sale is rounded up to whole shares,
  so that the cash is reached or a little more. Shares that are then not
  needed stay, the most expensive ones first. A second click allows parts of
  a share again.

**Exemption order for** this year is not entered here. It is the amount of this bank in the
tab **Exemption Order**, see [exemption-order.md](exemption-order.md); all banks abroad have
one together. What the bank taxed so far in the year uses it up first, and the rest covers
the gain of the sale. Abroad, what the other banks have taxed uses it as well: a loss of
the sale that frees a part of the amount lowers their tax first, except on a line for
which an amount is entered.
- **Price of single securities**, closed at first. **Change in %** is the change of this
  security against its last known price: `-20` for a fifth less. It counts in place of
  the market change, not on top of it. The table also shows the simulated price, and the
  value and the gain of all shares held at that price.

The result follows while something is typed or the slider is moved. A change in
percent stays until it is reset, and follows the last known price: when PP gets
newer prices, it is a change of these. The simulated prices are not used in the
other tabs.

The tax rate is both rates of the tab [Tax Rate](vorabpauschale.md#the-tab-tax-rate) in
one, 26.375 %: a bank rounds its tax in two steps, so it can take a cent more or less.
The losses are those in the tab [Loss Pots](loss-pots.md).

## What is shown

A line above the figures says what kind of sale the best one is:

- one with tax;
- one without tax that brings back tax of this year, with the amount;
- one without tax because the exemption order covers its gain, with the amount;
- one with neither tax nor losses that are left;
- one without tax after which losses are left.

At a tax rate of 0 % no sale costs tax; the best one is then the one with the smallest gain
that would be taxed. Then:

| Figure | Content |
|---|---|
| **Paid out after tax** | Sold for - tax. This is the cash asked for, or a little more with whole shares only |
| **Sold for** | shares sold x simulated price |
| **Gain / loss** | sold for - cost - Vorabpauschale |
| **Taxable** | the part of all gains and losses that counts for the tax |
| **Tax** | tax rate x the gain that is left after all losses that may lower it, and after the exemption order. Never below zero: tax that comes back is only named in the line above |
| **Stock losses afterwards**, **Other losses afterwards** | the losses that are left in both pots after the sale. There can be a tax and losses at once: a tax on the gain of a fund, and losses on stocks |
| **Exemption order afterwards** | what is left of it for this year |

One table lists the securities to sell with the number of shares. This is what
is chosen. The other one shows what follows from it: the tranches this takes,
the oldest first, with the shares sold and left of each.

- If all shares together do not bring the cash, the page says how much they
  bring and shows the sale of all of them.
- A security without a last price, without an exchange rate or with a tranche
  of unknown cost is left out, and the page names it.
- Each figure is rounded on its own when it is written, so the lines of a
  table can differ from their total by a cent.

## How it is found

`calculating/optimizer/curves.js` draws a curve for each security: the taxable gain
of its oldest shares against the money they are sold for. A curve can bend both
ways, because shares with a loss can stand behind shares with a gain. So it is also
drawn as two simple lines: one that is nowhere above the curve, and one that is
nowhere below it. For these it is right to take the cheapest piece first.

What the bank taxed in this year, and the losses in its pots, count like a sale that was
made before: their gains and losses are part of the sum, and the tax on them is paid. What
is left of the exemption order counts there like a loss. Only what is taxed on top of that
lowers the cash.

`calculating/optimizer/best_sale.js` searches twice, with `solving.js`:

1. for the smallest gain that has to be taxed in the year. If tax is due, more has to
   be sold to pay it, so the money and the tax are searched together.
2. among the sales with this taxed gain, for the largest gain as a whole. What
   it is less than the taxed gain is the loss that is left.

Each search begins with the simple lines. They say what no sale can be better
than. Where a line is not the curve itself, the curve is cut in two, and both
halves are searched if they could still hold a better sale. What is left out
this way is better by no more than half a cent. The unit tests compare the best
sale of 120 accounts made up by chance with every sale that could be the best.

A search ends after 2,000 steps with the best sale found so far. Accounts made up like
savings plans, with 80 securities of up to 60 tranches each, needed at most about 100
steps: about 15 milliseconds on average and at most about 0.2 seconds. If the prices of
the purchases have nothing to do with each other, so many tranches can take a few
seconds.

## What is not covered

What concerns the whole plugin is in
[taxes-germany.md](taxes-germany.md#what-is-not-covered).

- The fees of the sale, and different prices for a large number of shares.
- What will still be sold in this year. A later loss brings back tax of this sale too.
- Shares that were moved from a bank abroad to one in Germany. This bank takes more tax at
  the sale than the page says, so less is paid out at first. The tax return gets the
  difference back, see [vorabpauschale.md](vorabpauschale.md#a-bank-abroad).
- The best sale brings exactly the cash asked for. In rare cases selling more
  than that would cost less tax, because a loss stands behind a gain, or bring back
  more tax of this year; the page does not say so. A larger amount can be entered to
  see it.
- With **Whole shares only**, the best sale is rounded; it is not the best of
  all sales of whole shares. Up to one share more of each security is sold,
  and the tax on it can be more than what another mix would cost.
- Only one securities account at a time.
- What was entered for single lines in the tab **Taxable Events** as covered by losses or
  by the exemption order counts: the sale starts from the pots and from the order as they
  are left. Three things are simplified. A loss of the sale does not bring back the tax on
  the rest of a gain whose covered losses were entered. If less of the order was entered
  for a line of this bank than it could cover, the sale counts as if the rest of the
  order covered that line after all: a gain does not use what that leaves, and after a
  loss the tax that comes back and **Exemption order afterwards** can be off. And if
  more of the order was entered for the lines of a year than the bank has, which the tab
  **Checks** reports, the sale counts as if the order were just used up: **Exemption
  order afterwards** can then be too high, and at a bank abroad a loss can bring back
  more tax than it does once it is booked.

## What it was compared with

- A worked example of the Federal Ministry of Finance: an exemption order that is free
  again after a loss ([letter of 14 May 2025](https://datenbank.nwb.de/Dokument/1069375/),
  no. 230). It is a unit test.
- The formula of [pp-steuerschaetzer](https://github.com/inazr/pp-steuerschaetzer): the
  same tax and the same losses afterwards for 3,000 sales made up by chance, about half of
  them with an exemption order.
