# The tranches in the plugin `taxes_germany`

How the plugin knows which shares are where, when they were bought and for how
much, and what the tab **Tranches** shows of it. The overview of the plugin is
[taxes-germany.md](taxes-germany.md).

## What a tranche is

A tranche is the shares of a security that came into a securities account at
the same moment for the same price. A security in a securities account often
consists of several tranches: one per purchase that was not sold completely.

```
bought 10 shares at 100, later 4 shares at 120   ->  two tranches: 10 at 100, 4 at 120
```

Whatever happens to the shares, they keep

- the day on which they were bought;
- what they cost, with the fees and taxes of the purchase;
- the Vorabpauschale of every year at whose end they were held, and in which
  securities account that was;
- the tax on it: what was paid, with the reference of the payment, and what is still
  open.

If some of the shares are sold or moved, both parts keep all of it for their own
shares: a third of the shares has a third of the Vorabpauschale. The
[example](vorabpauschale.md#example) shows it with figures.

## The order

German banks sell the shares of a securities account in the order in which
they were bought: first in, first out (FIFO,
[section 20 (4) of the Income Tax Act](https://www.gesetze-im-internet.de/estg/__20.html)).
This holds for the Vorabpauschale too. The page lists the tranches of a security in
that order; the column **Sold as** counts it. Each securities account is counted
on its own: a sale in one account never takes shares of another.

| Transaction | What it does |
|---|---|
| **Buy** | adds a tranche |
| **Sell** | takes the oldest shares. A tranche that is only partly sold stays with the rest of its shares |
| **Securities transfer** | moves the oldest shares, or [the ones that were entered](#which-shares-were-moved). In the receiving account they are sorted by the day of their purchase among the shares already there |
| **Delivery (outbound)** | takes the oldest shares, or the ones that were entered. It is no sale |
| **Delivery (inbound)** | adds a tranche that was bought on that day, unless [something else was entered](#where-delivered-shares-came-from) |

All other transactions leave the shares as they are. A **Dividend** lowers the
Vorabpauschale of its year, and **Taxes** and **Tax refund** can have paid the tax
on one, see [tax-payments.md](tax-payments.md).

Two bookings with the same date, time, price, currency and kind are one
tranche. If a tranche was moved in part and the rest follows later, the two parts
are one tranche again.

## How the transactions are booked

The transactions with securities are booked one after the other, and the
tranches of every securities account are kept until the last one is booked:

1. by day;
2. within a day: what comes in (purchases, inbound deliveries), then the
   transfers, then what goes out (sales, outbound deliveries).

The time of day is not used for this order. It is often missing or wrong in
PP: a sale entered by hand without a time would otherwise come before the
purchase of the same day that was imported with one. Several transfers of one
day that pass shares on (A to B, B to C) are booked in that order, and an inbound
delivery after the outbound one its shares came from.

## The tab Tranches

The tab lists every securities account, below it its securities, and open, a
security shows its tranches:

| Column | Content |
|---|---|
| **Sold as** | the place in the order of sale |
| **Acquired** | the day of the purchase |
| **Shares** | |
| **Purchase price per share**, **Purchase value** | what was paid for one share and for all shares of the line, with the fees and taxes of the purchase |
| **Value now** | shares x last price |
| **Change in %** | the value now against the purchase value |
| **Vorabpauschale** | what a sale now would deduct for the years before this one |
| **Gain / loss** | value now - purchase value - Vorabpauschale |
| **Tax if sold now** | gain x (1 - tax-free part of the security type) x tax rate, and 0 for a loss. The losses in the [loss pots](loss-pots.md) and the exemption order are not counted here |
| **Vorabpauschale tax paid** | the part of these shares in the tax that was paid for the years before this one |
| **Vorabpauschale tax still open** | their part in the tax for these years that is not paid yet, also if it is not due yet: with a bank abroad it is paid a year later |
| **Vorabpauschale tax expected for** this year | their part in the tax for this year, as if it ended today with the last price. It is not owed yet: there is none for shares that are sold before the end of the year |
| **Remark** | a field for a note of your own. It belongs to the purchase, see [tax-payments.md](tax-payments.md#remarks) |

```
30 shares bought at 100, last price 140, equity fund, Vorabpauschale 2023: 42.39
purchase value  30 x 100 = 3,000    value now  30 x 140 = 4,200    change  1,200 / 3,000 = +40 %
gain            4,200 - 3,000 - 42.39 = 1,157.61
tax             1,157.61 x 70 % x 26.375 % = 213.72
```

- All amounts are in the base currency of the file. The purchase value is converted
  with PP's exchange rate of the day of the purchase, as the law wants it, and the
  value now with the last one.
- The last price is the newest one PP knows. The tax rate is both rates of the tab
  [Tax Rate](vorabpauschale.md#the-tab-tax-rate) in one, 26.375 %: a bank rounds its tax
  in two steps, so it can take a cent more or less.
- The line **Total** has the tax if all shares of the security are sold. A loss on one
  tranche then lowers the tax on the others, so it can be less than the sum of the lines
  above it.
- A tranche has several lines if its shares were not always together: each line
  is shares that came with the same purchase and were in the same securities
  accounts since. Only these have the same Vorabpauschale.
- If a figure is missing, everything that depends on it is missing too, also in
  the line **Total**.
- If the Vorabpauschale of a year [cannot be calculated](vorabpauschale.md#the-tab-vorabpauschale),
  that of the tranche is missing, and with it the gain and the tax if sold now, until the
  amount is entered in the tab **Vorabpauschale**. A sale deducts nothing for such a year,
  also one in the tab [Sale Optimizer](sale-optimizer.md).
- Only the open and the expected tax are the sum of what is known: a year that cannot be
  calculated is left out. If that leaves no amount, they are missing as well.
- The [example](vorabpauschale.md#example) shows the open and the expected tax with
  figures.

**Details** opens a window with everything about these shares: how they were
bought, a line for each year at whose end they were held, and their history. The line
of a year says

- in which securities account they were then, and how many months count;
- the January of the virtual gain, and what counts of the Vorabpauschale;
- the year in which the tax is paid, the tax that is owed, what was paid of it and what
  is still open;
- with which payment it was paid or, without one,
  [how the tax stands](tax-payments.md#status).

The line of this year is a preview with the last price.

### The history

The history lists every transaction that brought shares of the tranche, took some
of them or moved them, the last one booked on top. The last column says what was
left of the tranche in the securities account; for a transfer, in both.

```
10 bought in A, 1 sold in A, 4 moved to B, 1 sold in B:

history of the tranche in B                    history of the tranche in A
Sell      B        -1     3                    Transfer  A -> B    4    A: 5 · B: 4
Transfer  A -> B    4    A: 5 · B: 4           Sell      A        -1     9
Sell      A        -1     9                    Buy       A       +10    10
Buy       A       +10    10
```

- Shares that were moved know what happened to their tranche before they
  left, but not what happened afterwards to the shares that stayed, and the
  other way round: the sale in B is not in the history of the shares in A.
- If the parts of a tranche come together again in one securities account,
  the tranche has the history of both parts; a transaction both know is
  listed once.

## Deliveries and transfers

Some transactions do not say everything about the shares they move. For these,
something can be entered in **Deliveries and transfers**, at the end of the tab.
It changes the tranches, so it counts when the plugin is opened the next time.

### Where delivered shares came from

An inbound delivery counts as a purchase of its day for the value booked with
it. That is right for a purchase that was entered as a delivery, and wrong for
shares that were bought before. One of these can be chosen:

- **came from …**: the outbound delivery with which the shares left another
  securities account of the file. They keep everything, as after a transfer. Only
  outbound deliveries of the same security on the same day or before are
  offered. If more shares arrive than left, the rest counts as bought on the day
  of the delivery.
- **were bought earlier**: with the day, the purchase price per share with fees, and the
  Vorabpauschale per share that was taxed before the delivery. The amounts are in
  the base currency of the file. This is for shares from a bank that is not in the
  file, for a gift and for an inheritance: who gets the shares takes over the cost
  and the Vorabpauschale of the one who gave them (letter of the Federal Ministry of
  Finance [of 5 September 2023](https://www.bzst.de/SharedDocs/BMF/DE/Downloads/bmf_schreiben_20230905_InvStG_18_anwendung.pdf?__blob=publicationFile&v=2),
  no. 19.4a). Without a purchase price the value of the delivery counts.

The years after the delivery need no entry: their Vorabpauschale is calculated like
that of all other shares.

### Which shares were moved

A transfer and an outbound delivery of a part of the shares take the oldest ones.
Banks usually do it like this, but no rule was found that says they must. If the
bank moved others, the number of shares of each purchase can be entered. What is
missing to the shares of the transaction is taken from the oldest.

A sale has no such choice.

## The checks

The tab **Checks** says whether the tranches add up.

**After each transaction.** For every securities account the transaction
changed, the shares of all tranches are compared with the shares booked so
far. The latter are a plain sum, kept apart from the tranches: purchases and
what was received added, sales and what was sent subtracted. A transfer is
checked on both sides.

**Result against Portfolio Performance.** PP hands over the shares it counts
itself per security and securities account (`statementOfAssets`), for today. The
tranches as of that day are compared with them.

Each line has **OK** or **Differs**, and the last transaction booked is on top.
If something differs, the tab **Tranches** says so at its top. What a difference means:

- After a transaction: the file sells or transfers more shares than the
  securities account held at that point. The transaction is booked as far as
  possible. Shares that arrive by a transfer although the sending account did
  not hold them become a tranche without cost, named as such.
- Against PP: the plugin and PP count differently. That is an error of the
  plugin, or a kind of booking it does not know.

## What is not covered

What concerns the whole plugin is in
[taxes-germany.md](taxes-germany.md#what-is-not-covered).

- One inbound delivery with shares of several purchases: only one day and one
  purchase price can be entered for it. It can be split into several deliveries in PP.
- Shares that were in no securities account at the end of a year, because the
  outbound delivery was in one year and the inbound one in the next. No
  Vorabpauschale is counted for that year, and the tab **Checks** says so. A
  transfer in place of the two deliveries avoids it.
- The order within a day follows the rule above, not the time of day. Two
  purchases of the same day keep the order of their times.
- What a tranche is worth is calculated without the fees of a sale.
- The open tax is that on the shares that are held. What is open for shares that were
  sold since is only in the tab **Taxable Events**.
- After a share split, what was entered for a delivery or a transfer has to be
  entered again: PP converts only its own transactions.
- The history has no amounts, only shares.
