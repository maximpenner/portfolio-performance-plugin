# The tax payments in the plugin `taxes_germany`

What is owed for everything that is taxed, a Vorabpauschale, a
[sale, a dividend or interest](#sales-and-income), and which tax was paid for it.
Portfolio Performance (PP) knows that a tax was booked, and
often for which security, but not what it was for. This document says how the plugin finds
that out, and what can be entered where it cannot. The overview of the plugin is
[taxes-germany.md](taxes-germany.md).

**A payment proves and checks. It does not change what a sale deducts.** A sale
deducts the Vorabpauschale that counts, see
[vorabpauschale.md](vorabpauschale.md#what-counts), and not the tax that was paid
for it.

## The ways to a Vorabpauschale

| Way | For | To do |
|---|---|---|
| [automatic](#automatic) | a tax with the word "Vorabpauschale" in its note | nothing |
| [suggested](#suggested) | a tax without this word whose security, date and amount fit | a click on **Accept** |
| [by hand](#by-hand) | every other payment, and all that is to be changed | **Assign** or **Change**, or enter the reference of the transaction |
| [with the tax return](#paid-with-the-tax-return) | a bank abroad | enter an amount and the reference of the transaction |

Each of them assigns a payment, or a part of it, to a security in a securities
account at the end of a year. From there it goes on to the tranches, in the same
proportion as the Vorabpauschale itself: by their shares and by the months they
count for. The [example](vorabpauschale.md#example) shows it with figures.

## Automatic

A tax or a tax refund is assigned without any entry if it has the word
"Vorabpauschale" in its note, or in the name of the file it was imported from.
"Vorabpausch." and capital letters count too. The transaction says the rest
itself:

| Needed | Taken from |
|---|---|
| the security | the security of the transaction |
| the year of the base rate | the first year written after the word, otherwise the first one before it. Without one it is the year before the booking, because a bank in Germany takes the tax in January; for a bank abroad it is two years before the booking, see [which year is which](vorabpauschale.md#which-year-is-which). A tax from January to April is the one of a bank in Germany if one that had the security used the cash account |
| the securities account | the one whose reference account was booked. If none of them was: the one that held the security at the end of the year, if there was only one |

A year counts only if there can have been a Vorabpauschale: from 2018 on, and
before the year of the booking.

| Booked on | Note | Assigned to |
|---|---|---|
| 17 January 2025 | Vorabpauschale 2024 | 2024 |
| 17 January 2025 | Vorabpauschale 12,34 EUR | 2024, the year before the booking |
| 17 January 2025 | Ref. no.: 20231231 \| Vorabpauschale as of 31.12.2024 | 2024 |
| 17 January 2025 | Vorabpauschale 2023 | 2023 |
| 14 August 2026, bank abroad | Vorabpauschale | 2024, paid with the tax return for 2025 |

If several securities accounts share the cash account that was booked, the bank
took one amount for all of them. It is split by the calculated tax or, if none is
due, by the Vorabpauschale. The parts add up to the amount, to the cent.

If something is missing, the payment is not assigned, and the tab **Checks** says
so:

| Finding | What helps |
|---|---|
| A payment names no security | choose the security in PP, or add the payment [by hand](#by-hand) |
| A payment cannot be assigned: the security was not held at the end of the year | correct the year in the note, or a purchase or a sale that is missing or has a wrong day |
| A payment cannot be assigned: several securities accounts held it, and none of them uses this cash account | add it by hand |
| A payment cannot be counted | its currency has no exchange rate in PP |

## Suggested

The imports of PP write the word only for a few banks, for example Comdirect,
ebase and Trade Republic. For most others the note has the number of the document,
or there is none. The tab **Taxable Events** therefore lists what is probably the
tax on a Vorabpauschale. All of this has to fit:

- it is a tax, not a refund, and it was booked with a security;
- it was booked from January to April of the year after the one of the base rate,
  which is when banks in Germany take the tax. For a bank abroad nothing is
  suggested: a tax return can be paid at any time of a year;
- the securities account is known, as for an automatic assignment;
- the tax is still open, and the payment is not more than what is open. A tenth
  more, or 1 in the currency of the file, is accepted: the bank calculates with
  other prices.

A smaller amount fits too, because the bank may have used an exemption order that is not
entered yet. If two payments fit the same Vorabpauschale, the second one is suggested only
if it also fits what the first one leaves open.

A suggestion does not count until it is accepted. **Accept** makes it a payment
[by hand](#by-hand). **Ignore** says that it was for something else: it is not
suggested again, but can still be added by hand. **Accept all** accepts all that
are listed.

## By hand

There are two ways, both in the tab **Taxable Events**.

**For one security**: click **Assign** beside the payment, under **All tax payments** in
the year in which it was booked. Once the payment is assigned to something, the button is
called **Change**. The window that opens shows everything PP knows about the transaction,
and what it was for. Choose the Vorabpauschale it was for, by year, security and
securities account, and click **Add**. Those of the security that was booked come first in
the list, and [sales and income](#sales-and-income) last. What the payment is assigned to
already stays, also if that was done automatically.

**For all funds of a bank**: under **Owed and paid**, open the year in which the bank took
the tax, which is the one after the year of the base rate, and in it the securities
account. Enter the reference in its last line, **Total**, and click **Add**. That helps with
a bank that takes one amount for all funds. Each line except **External losses** has the
same fields, for a payment that was for it alone. A click on a reference in the tab, or in the plugins
`all_transactions` and `search_transactions`, copies it, see
[references.md](../../../../docs/references.md). Once a reference is typed, a box beside
the field shows [the transaction](#what-a-reference-stands-for). The amount is split over
the lines by the tax that is still open. If no amount is entered, it is what is still
open; or the whole payment, if that is less or
[about the same](#status). Where no tax is open, or none
is known, the amount has to be entered; of a refund it is then all that is left of it.

- **Amount** is the part of the payment that was for this. In the window of a
  payment the parts without an amount of their own share what is left, by the
  calculated tax.
- **One payment for several securities or years**: they are added one after the
  other.
- **Several payments for one security**, for example a tax and a later
  correction, or a tax that was paid from two banks: they are added one after the
  other, and all of them are added up.
- Taxes, tax refunds, deposits and withdrawals can be assigned. A refund and a deposit
  count below zero: something came back. A deposit and a withdrawal are listed once
  their reference was entered under **Owed and paid**.

```
                               fund A      fund B      fund C
calculated tax                  18.46        9.23        9.23
one payment of 40.00, added to all three, with an amount for fund B:
entered                          none       10.00        none
counted                         20.00       10.00       10.00      30.00 split by 18.46 : 9.23
```

The amount of each part stands in a field of the window, where another one can be
entered. An automatic payment is then one by hand, until the field is emptied again.
**Remove** says that the payment was not for this security: an automatic one is not
assigned to it again unless it is added by hand.

## Paid with the tax return

A bank abroad takes no German tax. The Vorabpauschale is declared in the tax
return for the year of the virtual gain, and the tax on it is one part of the
amount the tax office asks for. With the base rate of 2024 the virtual gain is made
in 2025, and the tax is paid in 2026 with the tax return for 2025, see
[which year is which](vorabpauschale.md#which-year-is-which).

1. In the tab **Location**, choose **abroad** for the securities account.
2. Book the payment to the tax office in PP, as **Taxes** or as **Withdrawal**, and
   copy its reference.
3. In the tab **Taxable Events**, under **Owed and paid**, open the year for which the tax
   return was made, and in it the securities account. Its lines are what the tax return
   has of this bank: the Vorabpauschale of the year before, and the sales, dividends and
   interest of the year.
4. Enter the reference in its last line, **Total, tax return for** the year, and how much
   of the payment was for this bank. If there were several payments, add one after the
   other.
5. If the tax return was for several banks abroad, enter the same reference at each of
   them, with its part.

The tax office does not say how much of its amount was for one bank. If it is not known,
the field **Amount** can stay empty: then it is the tax that is still open by the
calculation of the plugin. The sum of these last lines of all securities accounts abroad is
what the plugin has for the tax return as a whole. The tax office can come to less,
because it sets off a loss at one bank abroad against a gain at another, see
[loss-pots.md](loss-pots.md#what-is-not-covered).

The amount is split over the lines of the securities account, by the tax that is still
open. Each part is entered as an amount of its own, can be changed in the window of the
payment, and is marked **with the tax return**. A payment can also be added to a single
line. The window of a tranche shows what was paid for its Vorabpauschale with the
reference, also after the shares were moved.

```
Vorabpauschale 2024, a fund at each of two banks  tax 19.53 and 9.23, together 28.76
payment to the tax office in 2026                 812.40
entered at the first bank: 19.53, or nothing      19.53 was paid there
entered at the second one: 9.23, or nothing       9.23 was paid there
what is left, "For other taxes"                   783.64
```

- The same payment can be entered for several years, and a year can have several
  payments.
- If the tax return ended with a refund, the part for the Vorabpauschale is
  still entered above zero. What is left is then further below zero than the
  refund: that much would have come back without the Vorabpauschale.
- Before the year in which the tax return can be made, the tax is
  [not due yet](#status), and needs no attention.
- A tax with the word "Vorabpauschale" and a security is assigned
  automatically also for a bank abroad.

## Sales and income

**Owed and paid** lists every sale, dividend and interest: the tax that is owed for it,
what was paid, and what is still open. When the tax is paid depends on the bank:

| At a bank | A gain, a dividend or interest | A sale with a loss |
|---|---|---|
| in Germany | the bank takes the tax at once. The tax that PP has booked with the transaction counts as paid, nothing is to do | nothing is owed. If tax was taken earlier in the same year, a part of it comes back: the tax owed is below zero |
| abroad | the tax is **pending** until it was paid with the tax return in the next year, and the payment was added | nothing is owed. The loss lowers the other gains of this securities account in the tax return |

**The tax owed** is the tax on what the losses and the exemption order leave of the gain or
the income. It is calculated and cannot be entered. If the bank calculated something else,
that is said by what it is calculated from:

- **What the losses or the exemption order covered** of a line is entered in the columns
  **Covered by losses** and **Covered by exemption order**. This is what the bank used of
  its pools, so the other lines, and what is left in the tabs **Loss Pots** and
  **Exemption Order**, follow from it; see
  [loss-pots.md](loss-pots.md#if-the-bank-used-another-amount) and
  [exemption-order.md](exemption-order.md#if-the-bank-used-another-amount).
- **Another amount of a Vorabpauschale**, or none, is entered as
  **Vorabpauschale overwrite** in the tab **Vorabpauschale**: the tax here follows from it,
  and so does [what a later sale deducts](vorabpauschale.md#what-counts).

An empty field for what is covered shows the calculated amount again.

**A payment is added** by its reference, as everywhere in this tab:

- **In a line**, for this one.
- **In the last line** of the securities account, for everything in it. The amount is split
  over the lines that are still open, by what is open of each. If a tax return was for
  several banks, enter the reference at each of them, with its part.
- **In the window of the payment**, one after the other.
- A sale can have several payments, for example two instalments, and a payment can be for
  several sales.
- If a line is given no amount, it is what is still open there; or the rest of the payment,
  if that is less or about the same. Of a refund it is all that is left of it if nothing is
  open. If tax is open, enter the amount of the refund, below zero: otherwise the open tax
  counts as paid with it.
- **A tax refund** is added the same way and lowers what was paid. It can be for a loss that
  brings back tax, or for a sale of which the bank took too much, for example because the
  exemption order was only used in the tax return. In the first case the tax owed is below
  zero already. In the second one enter the order in the tab **Exemption Order**: the tax
  owed then is lower by the refund.

```
                                      owed      booked    payments    status
gain, bank in Germany               195.17      195.17                paid
loss after it, bank in Germany      -47.47        0.00                tax comes back
    with the refund                 -47.47        0.00      -47.47    paid
gain, bank abroad                    73.85        0.00                pending: tax return
    first instalment                 73.85        0.00       40.00    pending: tax return
    second instalment                73.85        0.00       33.85    paid
```

What each [status](#status) means is said below.

A tax that PP has booked with a transaction at a bank abroad is one of the other country.
It is not counted as paid. With a bank in Germany it is in what was booked: if that is more
than the tax owed, the line counts as paid.

Two files show all of this: `testfiles_pp/sales.xml` has 22 sales with their payments, see
[docs/testfiles.md](../../../../docs/testfiles.md), and `tests/test_simulation.py` makes up
lists of about 1,500 transactions, whose tax is calculated a second time in another way.

## Status

| Status | Meaning |
|---|---|
| paid | about the tax owed was paid: a tenth more or less, or 1 in the currency of the file. Also if a bank in Germany booked more with a dividend or interest: the tax of another country is in it |
| another amount was paid | the difference is larger. For a sale, a dividend or interest at a bank abroad only if too much was paid, or a refund was added where none was owed |
| open | a tax is due, and no payment is known: a bank in Germany should have taken it, or the Vorabpauschale of a bank abroad was not paid with the tax return |
| not due yet | a Vorabpauschale before its tax has to be paid: a bank in Germany takes it until the end of January, and with a bank abroad it is paid in the next year |
| pending: tax return | a sale, a dividend or interest at a bank abroad: not paid yet, or only a part |
| tax comes back | a loss brings back tax, and no refund was added |
| no tax due | nothing is taxable, or the losses and the exemption order cover it, also if the order leaves [a small rest](exemption-order.md#if-the-bank-used-another-amount) |
| set to zero | it was entered that the Vorabpauschale does not count |
| cannot be calculated | of a Vorabpauschale a price, its exchange rate or the base rate is missing, whatever was paid. Of a sale, a dividend or interest the gain or the amount is not known: a cost or an exchange rate is missing |
| year not over | a Vorabpauschale that is calculated as if the year ended today |
| no fund | there is no Vorabpauschale on this security, but a payment was assigned to it |

To check are the lines that are open, that were paid with another amount, or that are
still pending once the year is over. A Vorabpauschale, a dividend or interest that cannot
be calculated is one too; a sale whose gain is not known has a line of its own in the tab
**Checks**. The year and the securities account say how many of them there are.

Tax that comes back is not missed: a bank often lowers the tax of the next sale by it
instead of booking a refund. The next sale then says that another amount was paid: enter
the loss as what that sale **covered by losses**. The loss then brings back nothing, and
the tax of the sale is the one the bank took.

Nothing is still open where no tax is owed, also if a refund was added there.

## The tab Taxable Events

**Owed and paid** has a section for every year in which something is taxed, the latest on
top. Its heading says what that is, the Vorabpauschale of the year before and the sales and
income of the year itself, and when the tax on it is paid. Behind it are the sums of the
year: the tax that is owed, what was paid of it and what is still open, and how many lines
are [to check](#status).

In it, each securities account has a section of its own, with its name and the same sums.
Open, it has a line for everything the bank taxes in the year, in the order in which it
taxes: each Vorabpauschale, sale, dividend and interest. The virtual gain of a
Vorabpauschale is made on the first working day of January, so it comes first.

| Column | Shows |
|---|---|
| **What** | the Vorabpauschale with the year of its base rate, or the type of the transaction; and the security |
| **Taxable** | the virtual gain, the gain of the sale or the income, without the tax-free part of the security type. A loss is below zero |
| **Covered by losses** | what the losses cover of it, see [loss-pots.md](loss-pots.md). The field shows the calculated amount; what the bank used for this gain [can be entered](loss-pots.md#if-the-bank-used-another-amount). For a loss nothing can be entered: its amount is what it puts into the pots, below zero |
| **Covered by exemption order** | what the exemption order covers of the rest, see [exemption-order.md](exemption-order.md). The field shows the calculated amount; what the bank used for this line [can be entered](exemption-order.md#if-the-bank-used-another-amount) |
| **Tax owed** | the tax on what is left, see [above](#sales-and-income). None if the exemption order left only a [small rest](#status) |
| **Tax paid** | the payments that were added, and the tax that the bank booked with the transaction |
| **Still open** | what is still to be paid |
| **Status** | how the tax stands, see [above](#status) |
| **Paid from** | the payments by the cash account they were booked in, with the sum of each account and the references. A tax can have been paid from several accounts, also at another bank than its own. **Change** opens the window of a payment |
| **Reference**, **Amount** | the fields to [add a payment](#by-hand) |
| **Remark** | a field for a note of your own, see [below](#remarks) |

- The last line, **Total**, is for the securities account as a whole: its sums, the status
  of the line that needs attention most, and the fields for a payment that was for several
  lines. With a bank abroad it is called **Total, tax return for** the year: this is its
  part of the tax return.
- A loss has amounts below zero: it goes into the loss pots, frees a part of the exemption
  order, or brings back tax. Nothing can be entered as covered by losses for it.
- **External losses** is the first line, in a year for which such losses are entered in
  the tab **Loss Pots**. They count from the start of the year and lower the tax on the
  lines that follow, so the line itself owes nothing, and no payment can be added to it,
  nor to **Total** if it is the only line. If a bank in Germany took the tax without them,
  add the refund of the tax return to the line whose tax was too high.
- What is entered for the lines can be more than the bank has: more losses than in its
  pots, or more than its exemption order. That counts, and the tab **Checks** says by how
  much.
- A Vorabpauschale is listed if it has a virtual gain, or a payment was assigned to it.
- What cannot be calculated, because a price or a base rate is missing, is left out of the
  sums. Where nothing else is in a sum, a dash stands in its place.
- The Vorabpauschale of the year that is not over is listed in the next year. It is
  calculated as if the year ended today, and no payment can be added to it yet.
- Years before 2009 are not listed: there were no loss pots before the flat tax.
- **Still open** behind a heading is what is still to be paid: tax that comes back does not
  lower it. What was paid too much for one line lowers no other tax, so it can be more than
  the difference of the other two sums.

**Suggestions** is shown if there are [any](#suggested).

**All tax payments** lists every tax and tax refund of the file, and each deposit and
withdrawal that was added as a payment. Each year in which something was booked has a
section that says how many there are. The latest is on top, among the years and in each of
them. The column **Was for** says what it was for, and how that came there: **automatic**, **by hand** or **with the tax return**. **For other taxes** is what
is left. **Assign** or **Change** opens the window of the payment, with its parts and
their amounts.

What is wrong is said by the tab **Checks**: a tax without a payment, a payment
that differs from the calculated tax, and more that was assigned than was paid; see
[taxes-germany.md](taxes-germany.md#what-needs-attention).

## What a reference stands for

While the pointer is on a reference, a box beside it shows the transaction: its type,
its date, the security, the accounts, the amount, the note and the file it was imported
from. This works in every tab and in the windows; only in the window of a payment there is
no box for its own reference, because all of this stands above it. A click copies the
reference.

## Remarks

These lines have a field **Remark** at their end:

| Tab | Lines | For example |
|---|---|---|
| **Vorabpauschale** | all | why another amount counts |
| **Taxable Events** | all of **Owed and paid** and of **All tax payments** | why a bank took another amount |
| **Loss Pots** | each year of a securities account, and each year of all of them together | where the external losses come from |
| **Tranches** | each tranche | why the shares were bought |

A remark changes no figure and settles nothing in the tab **Checks**.

- The remark on the Vorabpauschale of a security is shown in the tabs **Vorabpauschale** and
  **Taxable Events**, and can be changed in either of them. The remarks on the last lines of
  the two tabs are different ones, and so is the one on the loss pots.
- The remark on a tranche belongs to the purchase. It stays with the shares when some of
  them are sold or moved, so all lines of one purchase show the same remark. When all of
  them are sold, it is no longer shown.
- The field shows the first words. The button behind it opens a window with a large field
  for the whole remark, which can have several lines: a new line is typed there, in the
  small field Enter does nothing. The remark is also shown in full while the pointer is on
  the field.
- An empty field deletes the remark. **Reset state** above the page deletes all of them,
  together with everything else that was entered.

## What is not covered

What concerns the whole plugin is in
[taxes-germany.md](taxes-germany.md#what-is-not-covered).

- For a bank in Germany the tax counts as open from 1 February on, also if the
  bank takes it later.
- Another word than "Vorabpauschale" is not recognized, for example "VAP 2024".
  Such a payment is suggested if everything else fits.
- If the note has several years after the word, the first one counts.
- A refund is never suggested: it has to say the word, or be added by hand.
- The amounts that were split over the funds abroad stay as they are if the type of
  a fund or the losses in the tab **Loss Pots** are changed later. They can be changed
  one by one.
- Nothing is suggested or assigned automatically for sales and income.
- If a bank in Germany booked more tax with a dividend or interest than is owed, it counts as
  paid. Whether the rest is the tax of another country is not checked.
- A tax that a bank booked apart from the sale, the dividend or the interest, as a
  transaction of its own, is not counted with it. It can be added by its reference.
- A year of a securities account is listed although nothing was taxed in it if external
  losses are entered for it.
