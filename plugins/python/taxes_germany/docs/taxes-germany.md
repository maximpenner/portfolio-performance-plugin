# The plugin `taxes_germany`

The plugin calculates the German taxes on the securities of a file:

- the **Vorabpauschale** of each year, the yearly tax on funds that keep their
  income: the tax that is owed after losses and an **exemption order**, and the tax that
  was **paid** for it, by the bank or with the tax return;
- the **tax on every sale**: what is owed, what the bank took or was paid with the tax
  return, and what is still open;
- the **loss pots** of every bank: the losses it sets off against gains;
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
| **Instructions** | in short: what the Vorabpauschale is, the base rate of each year and when the tax on it is paid, an example, how to use the tabs, and how much a payment may differ from the calculated tax to count as paid | the tab itself |
| **Security Type** | what each security is: which kind of fund, a stock, or something else | [vorabpauschale.md](vorabpauschale.md#the-tab-security-type) |
| **Location** | where the bank of each securities account is: in Germany or abroad | [vorabpauschale.md](vorabpauschale.md#the-tab-location) |
| **Tax Rate** | the tax rate, and a base rate that is still missing | [vorabpauschale.md](vorabpauschale.md#the-tab-tax-rate) |
| **Loss Pots** | the losses of every bank, year by year, and everything that was taxed | [loss-pots.md](loss-pots.md) |
| **Vorabpauschale** | what is owed for the Vorabpauschale of each year, securities account and security, how it was calculated, what counts of it, and how much of the exemption order was used for it | [vorabpauschale.md](vorabpauschale.md#the-tab-vorabpauschale) |
| **Tax Payments** | what was paid of it; the tax that is owed and paid for every sale, and for the dividends and interest of banks abroad; and what every tax transaction was for | [tax-payments.md](tax-payments.md) |
| **Tranches** | what every securities account holds, tranche by tranche: cost, value, Vorabpauschale, gain, tax if sold now, and the tax on the Vorabpauschale: paid, still open, and expected for this year. Below that the deliveries and transfers for which something can be entered | [tranches.md](tranches.md) |
| **Sale Optimizer** | which shares to sell for an amount of cash with the least tax | [sale-optimizer.md](sale-optimizer.md) |
| **Checks** | what needs attention, and whether the tranches add up | [below](#what-needs-attention), [tranches.md](tranches.md#the-checks) |

Every tab lists the accounts by name.

## Where to start

1. Tab **Security Type**: choose another type for everything that is no equity fund, for
   example a stock. The type decides how much is free of tax, and which losses lower the
   tax.
2. Tab **Location**: choose **abroad** for every securities account whose bank is not
   in Germany. It decides in which year the tax is paid.
3. Tab **Tax Rate**: with church tax, choose another tax rate.
4. Tab **Loss Pots**: enter the losses each bank had before the first transaction, and
   the losses of a year that are not in the file.
5. Tab **Vorabpauschale**: enter for each security how much of the exemption order was
   used.
6. Tab **Tax Payments**: accept the suggestions, and add the payments that are
   still missing: for the Vorabpauschale, and for the sales at banks abroad.
7. Tab **Tranches**, **Deliveries and transfers**: for shares that were delivered
   from elsewhere, enter when they were bought.
8. Tab **Checks**: see what needs attention.

## What is entered

| What | Kept for | Entered in the tab |
|---|---|---|
| type: equity fund, mixed fund, real estate fund, foreign real estate fund, other fund, stock, other security | a security | **Security Type** |
| bank in Germany or abroad | a securities account | **Location** |
| the tax rate | the file | **Tax Rate** |
| a base rate that the plugin does not know yet | a year | **Tax Rate** |
| the losses at the start of a year, and external losses, for example from box spreads | a securities account and a year | **Loss Pots** |
| how much of the exemption order was used | a security in a securities account and a year | **Vorabpauschale** |
| what counts of a Vorabpauschale: zero, or another amount than the calculated one | the same | **Vorabpauschale**, **Details** |
| the tax that is owed, if it is not the calculated one | a sale, or a dividend or interest of a bank abroad | **Tax Payments** |
| which payment was for it, and how much of it | a Vorabpauschale, or one of these | **Tax Payments** |
| a [remark](tax-payments.md#remarks) | a line of the tables: a securities account in a year, one of its securities, a sale, a dividend or interest, all of these at a bank abroad in a year, or a payment | **Vorabpauschale**, **Tax Payments** |
| where delivered shares came from, or when they were bought | an inbound delivery | **Tranches** |
| which shares were moved, if not the oldest | a transfer or an outbound delivery | **Tranches** |
| the whole exemption order for this year | a securities account in Germany, or all those abroad, and a year | **Sale Optimizer** |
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
  the **Sale Optimizer** except the exemption order, and that a payment assigned
  [automatically](tax-payments.md#automatic) was removed. A payment that was added to a
  dividend or interest does nothing while its bank is in Germany.

## What needs attention

The first part of the tab **Checks** lists what the plugin finds. The number of
findings also stands in the tab **Vorabpauschale**.

| Finding | When |
|---|---|
| The tax is open | a tax is due, and no payment is known. In January a bank in Germany still has time |
| Another amount was paid | the payment differs from the calculated tax by more than a tenth and by more than 1 in the currency of the file |
| The Vorabpauschale cannot be calculated | a price, its exchange rate or the base rate is missing |
| Set to zero, but tax was paid; Tax was paid, but the security is no fund | an entry contradicts a payment |
| A payment names no security; A payment cannot be assigned; A payment cannot be counted | it says that it was for a Vorabpauschale, but not for which one, see [tax-payments.md](tax-payments.md#automatic), or its currency has no exchange rate |
| More was assigned than was paid | the parts entered for a payment are more than the payment |
| Tax on sales and income to check | it is open, another amount was paid, it is still pending once the year is over, or a dividend or interest cannot be calculated, see [tax-payments.md](tax-payments.md#sales-and-income) |
| Payments that may be for a Vorabpauschale | there are [suggestions](tax-payments.md#suggested) |
| Entries that no longer match anything in the file | see [above](#what-is-entered) |
| The cost of some shares is unknown | they came from a securities account that did not hold them, or their currency has no exchange rate |
| The value is unknown | the security has no price, or its currency no exchange rate |
| Shares bought before 2018 | further rules hold for a fund, see [below](#what-is-not-covered) |
| Shares were in no securities account at the end of a year | they left with a delivery and arrived in the next year: no Vorabpauschale is counted for the year |
| The gain of a sale is unknown | a cost or an exchange rate is missing, or more was sold than was held |
| A delivery looks like a move | an outbound delivery of as many shares was booked at most 90 days before, and nothing is entered for the inbound one |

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
- Taxes paid abroad. They can lower the German tax on a dividend. The tax that is owed then
  can be [entered](tax-payments.md#sales-and-income).
- A tax rate that is not the same for all years, because of the church tax or of a personal
  tax rate below 25 %. The one in the tab **Tax Rate** counts for all of them.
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
| | `calculating/cents.js` | how amounts are rounded and added up |
| | `calculating/tranches/` | the tranches and their history (`tranche.py`), the booking with its checks (`booking.py`), the comparison with PP (`comparison.py`), what can be entered for deliveries and transfers (`moves.py`), what a tranche carries and is worth (`tranches.js`) |
| | `calculating/lump_sum/` | the figures of the law (`rules.py`), prices and distributions of a year (`prices.py`, `distributions.py`), the Vorabpauschale (`lump_sum.py`), what counts, what an exemption order covers of it, and the tax (`lump_sum.js`) |
| | `calculating/lots.py` | what the shares of a tranche cost, and which years count for them |
| | `calculating/payments/` | the transactions that can be a payment (`payments.py`), what they say themselves (`assignment.py`), which payment was for what (`assignment.js`) |
| | `calculating/sales.py`, `sales.js` | which shares a past sale took, and what counts of its gain |
| | `calculating/income.py` | dividends, distributions and interest |
| | `calculating/accounts.py` | which securities account a cash account belongs to |
| | `calculating/loss_pots.js` | which losses lower which gains, year by year |
| | `calculating/banks.js` | everything a bank taxes, in its order, and the tax on it |
| | `calculating/events.js` | the tax on each sale, and on the income of banks abroad: what is owed, and how it stands |
| | `calculating/checks.js` | what needs attention |
| | `calculating/optimizer/` | a sale (`sale.js`), the best one (`best_sale.js`, `curves.js`, `solving.js`), the best one in whole shares (`whole_shares.js`) |
| | `calculating/listing.py` | the order in which securities accounts and securities are listed |
| Rendering | `rendering/page.py`, `.js`, `.css` | the page as a whole, and what its scripts share |
| | `rendering/page_data.py` | what Python hands to the scripts |
| | `rendering/figures.py`, `.js` | the places for the figures, and what fills them |
| | `rendering/tax_status.js` | when a tax is paid and how it stands, the same in every tab |
| | `rendering/security_type_tab.py`, `.js` | the tab **Security Type** |
| | `rendering/location_tab.py`, `.js` | the tab **Location** |
| | `rendering/tax_rate_tab.py`, `.js` | the tab **Tax Rate** |
| | `rendering/loss_pots_tab.py`, `.js` | the tab **Loss Pots** |
| | `rendering/obligations_tab.py`, `.js`, `obligation_window.py`, `lump_sum_math.py` | the tab **Vorabpauschale**, the window of a security in a year, and the calculation step by step |
| | `rendering/payments_tab.py`, `.js`, `sales_section.py`, `.js` | the tab **Tax Payments**, and its part for sales and income |
| | `rendering/paid_lines.js` | what both lists **Owed and paid** share: their sections, adding a payment, and what it was paid from |
| | `rendering/tranches_tab.py`, `.js`, `moves_section.py`, `.js`, `history.py` | the tab **Tranches** with its deliveries and transfers, and the history of a tranche |
| | `rendering/instructions_tab.py`, `optimizer_tab.py`, `.js`, `checks_tab.py`, `.js` | the other tabs |
| | `rendering/windows.py`, `.js`, `payment_window.js` | the windows of a tranche, a payment and the losses of a year |
| | `rendering/payment_form.py`, `.js` | the fields that assign a payment, in the tab **Tax Payments** and in the window of a payment |
| | `rendering/remarks.py`, `.js` | the fields for the remarks, in the tabs **Vorabpauschale** and **Tax Payments** |
| | `rendering/reference_hint.js` | the box that shows a transaction while the pointer is on its reference |
| | `rendering/labels.py` | every text of the page |
