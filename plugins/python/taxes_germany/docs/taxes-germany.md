# The plugin `taxes_germany`

The plugin calculates the German taxes on the securities of a file:

- the **Vorabpauschale** of each year, the yearly tax on funds that keep their
  income;
- the **loss pots** of every bank: the losses it sets off against gains;
- what the **exemption order** of every bank covers of the rest;
- the **tax** on every Vorabpauschale, sale, dividend and interest: what is owed after
  both, what the bank took or was **paid** with the tax return, and what is still open;
- the **tranches** that are held: which shares were bought when and for how much, in
  the order in which they are sold, the Vorabpauschale each of them carries, and the
  tax on it that was paid and that is still open;
- which shares to sell when cash is needed.

A Vorabpauschale and the tax paid for it belong to the shares: they move with them to
another securities account, and are split when a part of them is sold or moved.

The figures are an approximation from the data in Portfolio Performance (PP),
not tax advice.

## The tabs

| Tab | Shows | Described in |
|---|---|---|
| **Instructions** | in short: what the Vorabpauschale is, the base rate of each year and when the tax on it is paid, an example, how to use the tabs, how payments are assigned, and how much a payment may differ from the calculated tax to count as paid | the tab itself |
| **Location** | where the bank of each securities account is: in Germany or abroad | [vorabpauschale.md](vorabpauschale.md#the-tab-location) |
| **Exemption Order** | the exemption order of every bank, year by year, what is used of it, and the sum of all banks | [exemption-order.md](exemption-order.md) |
| **Loss Pots** | the losses of every bank, year by year, what is used of them, and the sum of all banks | [loss-pots.md](loss-pots.md) |
| **Security Type** | what each security is: which kind of fund, a stock, or something else | [vorabpauschale.md](vorabpauschale.md#the-tab-security-type) |
| **Tax Rate** | the flat tax and the solidarity surcharge, and a base rate that is still missing | [vorabpauschale.md](vorabpauschale.md#the-tab-tax-rate) |
| **Vorabpauschale** | the Vorabpauschale of each year, securities account and security, what is taxable of it and the tax on that, how it was calculated, and what counts of it | [vorabpauschale.md](vorabpauschale.md#the-tab-vorabpauschale) |
| **Taxable Events** | everything that is taxed, line by line: each Vorabpauschale, sale, dividend and interest, what the losses and the exemption order cover of it, the tax that is owed and paid; and what every tax transaction was for | [tax-payments.md](tax-payments.md) |
| **Tranches** | what every securities account holds, tranche by tranche: purchase value, value now, Vorabpauschale, gain, tax if sold now, and the tax on the Vorabpauschale: paid, still open, and expected for this year. Below that the deliveries and transfers for which something can be entered | [tranches.md](tranches.md) |
| **Sale Optimizer** | which shares to sell for an amount of cash with the least tax | [sale-optimizer.md](sale-optimizer.md) |
| **Checks** | what needs attention, and whether the tranches add up | [below](#what-needs-attention), [tranches.md](tranches.md#the-checks) |

The tabs **Location**, **Exemption Order** and **Loss Pots** stand under the heading
**Account**: what is entered for a securities account. **Security Type**, **Tax Rate**,
**Vorabpauschale** and **Taxable Events** stand under **Taxes**. The other tabs stand for
themselves.

Every tab lists the accounts by name.

## Where to start

1. Tab **Location**: choose **abroad** for every securities account whose bank is not
   in Germany. It decides in which year the tax is paid.
2. Tab **Exemption Order**: enter the exemption order each bank has for each year.
3. Tab **Loss Pots**: enter the losses each bank had before the first transaction, and
   the losses of a year that are not in the file.
4. Tab **Security Type**: choose another type for everything that is no equity fund, for
   example a stock. The type decides how much is free of tax, and which losses lower the
   tax.
5. Tab **Tax Rate**: nothing, unless you pay other rates than the flat tax of 25 % and the
   solidarity surcharge of 5.5 % of it.
6. Tab **Vorabpauschale**: nothing, unless another amount was taxed than the calculated
   one. Then enter it as **Vorabpauschale overwrite**: 0 if it was not taxed.
7. Tab **Taxable Events**: accept the suggestions, and add the payments that are
   still missing: for the Vorabpauschale, and for everything at banks abroad. If the bank
   covered another amount of a line with its losses or its exemption order, enter it in
   the line.
8. Tab **Tranches**, **Deliveries and transfers**: for shares that were delivered
   from elsewhere, enter when they were bought.
9. Tab **Checks**: see what needs attention.

## What is entered

| What | Kept for | Entered in the tab |
|---|---|---|
| the flat tax and the solidarity surcharge | the file | **Tax Rate** |
| a base rate that the plugin does not know yet | a year | **Tax Rate** |
| type: equity fund, mixed fund, real estate fund, foreign real estate fund, other fund, stock, other security | a security | **Security Type** |
| bank in Germany or abroad | a securities account | **Location** |
| the exemption order | a securities account and a year | **Exemption Order** |
| the losses at the start of a year, and external losses, for example from box spreads | a securities account and a year | **Loss Pots** |
| what counts of a Vorabpauschale: zero, or another amount than the calculated one | a security in a securities account and a year | **Vorabpauschale** |
| what the losses cover, if it is not the calculated amount | a Vorabpauschale, a sale with a gain, a dividend or interest | **Taxable Events** |
| what the exemption order covers, if it is not the calculated amount | a Vorabpauschale, a sale, a dividend or interest | **Taxable Events** |
| which payment was for it, and how much of it | a Vorabpauschale, a sale, a dividend or interest | **Taxable Events** |
| a [remark](tax-payments.md#remarks) | a line of the tables: a securities account in a year, one of its securities, its loss pots, its external losses, the loss pots of all securities accounts in a year, a sale, a dividend or interest, everything that is taxed at a securities account in a year, a payment, or a purchase | **Vorabpauschale**, **Taxable Events**, **Loss Pots**, **Tranches** |
| where delivered shares came from, or when they were bought | an inbound delivery | **Tranches** |
| which shares were moved, if not the oldest | a transfer or an outbound delivery | **Tranches** |
| cash, prices | the file | **Sale Optimizer** |

- PP keeps what is entered for each file, in
  `local/taxes_germany/state/state.json`; see
  [docs/api/plugin.md](../../../../docs/api/plugin.md#keeping-what-is-entered).
  Nothing is written into the file of PP. **Reset state** above the page
  deletes the entries of all files.
- Everything is calculated again while something is entered. Only a base rate and what
  is entered under **Deliveries and transfers** count when the plugin is opened the next
  time: the Vorabpauschale is calculated and the transactions are booked before the page
  is made.
- An entry belongs to the transaction, the security or the year it was made
  for. If that is gone from the file, the entry does nothing, the tab **Checks**
  counts it, and a button there removes it. A transaction that is deleted and
  entered or imported again is another one for PP.
- Not counted there, and kept until they are changed or **Reset state** deletes them,
  are the type of a security, the location of a bank, a base rate, what is entered in
  the **Sale Optimizer**, and that a payment assigned
  [automatically](tax-payments.md#automatic) was removed from something that is still in
  the file.

## What needs attention

The first part of the tab **Checks** lists what the plugin finds. Its column **Tab**
names the tabs a finding refers to, as in the table below. Each of these tabs says at
its top how many findings name it, and a tab that no finding names says nothing; the
tab **Checks** itself has the list. A Vorabpauschale whose tax is open or was paid with
another amount names **Taxable Events** alone, because the payments are there. How a
tax stands says [tax-payments.md](tax-payments.md#status).

| Finding | Tab | When |
|---|---|---|
| The tax is open | Taxable Events | a tax is due, and no payment is known. In January a bank in Germany still has time |
| Another amount was paid | Taxable Events | the payment differs from the calculated tax by more than a tenth and by more than 1 in the currency of the file |
| The Vorabpauschale cannot be calculated | Vorabpauschale, Taxable Events | a price, its exchange rate or the base rate is missing |
| Set to zero, but tax was paid | Vorabpauschale, Taxable Events | the zero entered for a Vorabpauschale contradicts its payment |
| Tax was paid, but the security is no fund | Security Type, Taxable Events | the type of the security contradicts the payment for its Vorabpauschale |
| A payment names no security; A payment cannot be assigned; A payment cannot be counted | Taxable Events | it says that it was for a Vorabpauschale, but not for which one, see [tax-payments.md](tax-payments.md#automatic), or its currency has no exchange rate |
| More was assigned than was paid | Taxable Events | the parts entered for a payment are more than the payment |
| More losses used than the bank has | Loss Pots, Taxable Events | what is entered as covered by losses for the lines of a year is more than all its losses, see [loss-pots.md](loss-pots.md#if-the-bank-used-another-amount) |
| More of the exemption order used than the bank has | Exemption Order, Taxable Events | what is entered as covered by the exemption order for the lines of a year is more than its order, see [exemption-order.md](exemption-order.md#if-the-bank-used-another-amount) |
| Tax on sales and income to check | Taxable Events | it is open, another amount was paid, it is still pending once the year is over, or a dividend or interest cannot be calculated, see [tax-payments.md](tax-payments.md#status) |
| Payments that may be for a Vorabpauschale | Taxable Events | there are [suggestions](tax-payments.md#suggested) |
| Entries that no longer match anything in the file | Checks | see [above](#what-is-entered) |
| The purchase price of some shares is unknown | Tranches | they came from a securities account that did not hold them, or their currency has no exchange rate |
| The value is unknown | Tranches | the security has no price, or its currency no exchange rate |
| Shares bought before 2018 | Tranches | further rules hold for a fund, see [below](#what-is-not-covered) |
| Shares were in no securities account at the end of a year | Tranches | they left with a delivery and arrived in the next year: no Vorabpauschale is counted for the year |
| The gain of a sale is unknown | Taxable Events | a purchase price or an exchange rate is missing, or more was sold than was held |
| A delivery looks like a move | Tranches | an outbound delivery of as many shares was booked at most 90 days before, and nothing is entered for the inbound one |

## What is not covered

What concerns only one of the tabs is said in its document.

- Funds bought before 2018. Their gain up to the end of 2017 is taxed by rules
  of its own
  ([section 56 of the Investment Tax Act](https://www.gesetze-im-internet.de/invstg_2018/__56.html)).
  The plugin calculates as if they had been bought by the present rules, and
  says so in the tab **Checks**.
- Stocks bought before 2009. A gain on them is free of tax
  ([section 52 (28) of the Income Tax Act](https://www.gesetze-im-internet.de/estg/__52.html));
  the plugin taxes it like any other.
- Funds that change their type or are merged. A change of the tax-free part
  counts as a sale and a new purchase
  ([section 22 of the Investment Tax Act](https://www.gesetze-im-internet.de/invstg_2018/__22.html)).
- Gains that are free of tax after a year, for example of cryptocurrencies or gold
  ([section 23 of the Income Tax Act](https://www.gesetze-im-internet.de/estg/__23.html)):
  every gain counts with the same tax rate.
- Taxes paid abroad. They can lower the German tax on a dividend; the plugin calculates the
  tax without them.
- Church tax.
- A tax rate that is not the same for all years, for example a personal tax rate below
  25 %. The rates in the tab **Tax Rate** count for all of them.
- A bank that rounds the flat tax another way than to the nearest cent: its tax is a cent
  more or less, see [the tab Tax Rate](vorabpauschale.md#the-tab-tax-rate).
- The tables cannot be sorted: their order is part of what they say.
- The plugin was written with files made up for it. It was compared with published
  examples and with other programs, see
  [vorabpauschale.md](vorabpauschale.md#what-it-was-compared-with) and
  [loss-pots.md](loss-pots.md#what-it-was-compared-with), but not with the
  statements of a bank.
- The unit tests cover what is calculated, in Python and in the page. The
  scripts that show it were tried by hand, in the browser PP uses on Linux.

## Where the code is

`plugins/python/taxes_germany/`. What does not depend on an entry is calculated in
Python before the page is made, the rest in the page by the scripts (`.js`).
`rendering/page.py` lists them in their order.

| Stage | Files | Do |
|---|---|---|
| | `taxes_germany.py` | the stages below, one after the other |
| Parsing | `parsing/arrangements.py` | what is entered for deliveries and transfers, and the base rates, as objects |
| | `parsing/entries.js` | everything that is entered: reads and changes it, and finds what belongs to nothing any more |
| Calculating | `calculating/__init__.py`, `results.js` | the steps below, one after the other, in Python and in the page |
| | `calculating/cents.js` | how amounts are rounded and added up, and the tax on an amount |
| | `calculating/tranches/` | the tranches and their history (`tranche.py`), the booking with its checks (`booking.py`), the comparison with PP (`comparison.py`), what can be entered for deliveries and transfers (`moves.py`), what a tranche carries and is worth (`tranches.js`) |
| | `calculating/lump_sum/` | the figures of the law (`rules.py`), prices and distributions of a year (`prices.py`, `distributions.py`), the Vorabpauschale (`lump_sum.py`), what counts of it and what is taxable (`lump_sum.js`) |
| | `calculating/lots.py` | what the shares of a tranche cost, and which years count for them |
| | `calculating/payments/` | the transactions that can be a payment (`payments.py`), what they say themselves (`assignment.py`), which payment was for what (`assignment.js`) |
| | `calculating/sales.py`, `sales.js` | which shares a past sale took, and what counts of its gain |
| | `calculating/income.py` | dividends, distributions and interest |
| | `calculating/accounts.py` | which securities account a cash account belongs to |
| | `calculating/loss_pots.js` | which losses lower which gains, year by year |
| | `calculating/exemption.js` | what an exemption order covers of what a bank taxes, step by step |
| | `calculating/banks.js` | everything a bank taxes, in its order, what the losses and the exemption order cover of it, and the tax on the rest; the exemption orders and the loss pots of all banks added up |
| | `calculating/events.js` | the tax on each sale, dividend and interest: what is owed, and how it stands |
| | `calculating/checks.js` | what needs attention |
| | `calculating/optimizer/` | a sale (`sale.js`), the best one (`best_sale.js`, `curves.js`, `solving.js`), the best one in whole shares (`whole_shares.js`) |
| | `calculating/listing.py` | the order in which securities accounts and securities are listed |
| Rendering | `rendering/page.py`, `.js`, `.css` | the page as a whole, and what its scripts share |
| | `rendering/page_data.py` | what Python hands to the scripts |
| | `rendering/figures.py`, `.js` | the places for the figures, and what fills them |
| | `rendering/tax_status.js` | when a tax is paid and how it stands, the same in every tab |
| | `rendering/location_tab.py`, `.js` | the tab **Location** |
| | `rendering/exemption_tab.py`, `.js` | the tab **Exemption Order** |
| | `rendering/loss_pots_tab.py`, `.js` | the tab **Loss Pots** |
| | `rendering/security_type_tab.py`, `.js` | the tab **Security Type** |
| | `rendering/tax_rate_tab.py`, `.js` | the tab **Tax Rate** |
| | `rendering/obligations_tab.py`, `.js`, `obligation_window.py`, `lump_sum_math.py` | the tab **Vorabpauschale**, the window of a security in a year, and the calculation step by step |
| | `rendering/payments_tab.py`, `.js`, `owed_section.py`, `.js` | the tab **Taxable Events**, and its part **Owed and paid** |
| | `rendering/paid_lines.js` | what the lists of the tab **Taxable Events** share: their sections, adding a payment, and what it was paid from |
| | `rendering/tranches_tab.py`, `.js`, `moves_section.py`, `.js`, `history.py` | the tab **Tranches** with its deliveries and transfers, and the history of a tranche |
| | `rendering/instructions_tab.py`, `optimizer_tab.py`, `.js`, `checks_tab.py`, `.js` | the other tabs |
| | `rendering/windows.py`, `.js`, `payment_window.js` | the windows of a tranche, a payment and the losses of a year |
| | `rendering/payment_form.py`, `.js` | the fields that assign a payment, in the tab **Taxable Events** and in the window of a payment |
| | `rendering/remarks.py`, `.js` | the fields for the remarks, in the tabs **Vorabpauschale**, **Taxable Events**, **Loss Pots** and **Tranches** |
| | `rendering/reference_hint.js` | the box that shows a transaction while the pointer is on its reference |
| | `rendering/labels.py` | every text of the page |
