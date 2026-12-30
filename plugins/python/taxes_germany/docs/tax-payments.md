# The tax payments in the plugin `taxes_germany`

Which tax was paid for which Vorabpauschale. Portfolio Performance (PP) knows
that a tax was booked, and often for which security, but not what it was for.
This document says how the plugin finds that out, and what can be entered where
it cannot. The overview of the plugin is [taxes-germany.md](taxes-germany.md).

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
| the year of the base rate | the first year written after the word, otherwise the first one before it. Without one it is the year before the booking, because a bank in Germany takes the tax in January; for a bank abroad it is two years before the booking, see [which year is which](vorabpauschale.md#which-year-is-which) |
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
or there is none. The tab **Tax Payments** therefore lists what is probably the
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

There are two ways, both in the tab **Tax Payments**.

**For one security**: click **Assign** beside the payment, under **All tax
payments**. Once the payment is assigned to something, the button is called **Change**.
The window that opens shows everything PP knows about the transaction, and what it was
for. Choose the Vorabpauschale it was for, by year, security and securities account, and
click **Add**. Those of the security that was booked come first in the list. What the
payment is assigned to already stays, also if that was done automatically.

**For all funds of a payment**: enter its reference in the line of the bank under
**Owed and paid**, and click **Add**. That helps with a bank that takes one amount for
all funds. A click on a reference in the tab, or in the plugins `all_transactions`
and `search_transactions`, copies it, see
[references.md](../../../../docs/references.md). Once a reference is typed, a box beside
the field shows [the transaction](#what-a-reference-stands-for). The amount is split over
the funds by the tax that is still open. If no amount is entered, it is what is still
open; or the whole payment, if that is less or
[about the same](vorabpauschale.md#the-tab-tax-obligations). Where no tax is open, or
none is known, the amount has to be entered.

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
3. In the tab **Tax Payments**, under **Owed and paid**, go to the line of the tax
   return: it names the year of the base rate and the one in which the tax is paid.
   Enter the reference, and how much of the payment was for the Vorabpauschale. If
   there were several payments, add one after the other.

The tax office does not say how much of its amount was for the Vorabpauschale.
If it is not known, the field **Amount** can stay empty: then it is the tax that is
still open by the calculation of the plugin. What the tax return comes to as a whole, with
sales, dividends and interest, is in the tab [Loss Pots](loss-pots.md#the-tab-loss-pots),
column **Tax without exemption order**.

The amount is split over the funds of all securities accounts abroad, by the tax
that is still open. Each part is entered as an amount of its own, can be changed in the
window of the payment, and is marked **with the tax return**. The window of a tranche
shows it with the reference, also after the shares were moved.

```
Vorabpauschale 2024, two funds abroad            tax 19.53 and 9.23, together 28.76
payment to the tax office in 2026                 812.40
entered with it: 28.76, or nothing                19.53 and 9.23 were paid for the two funds
what is left, "For other taxes"                   783.64
```

- The same payment can be entered for several years, and a year can have several
  payments.
- If the tax return ended with a refund, the part for the Vorabpauschale is
  still entered above zero. What is left is then further below zero than the
  refund: that much would have come back without the Vorabpauschale.
- Before the year in which the tax return can be made, the tax is
  [not due yet](vorabpauschale.md#the-tab-tax-obligations), and needs no attention.
- A tax with the word "Vorabpauschale" and a security is assigned
  automatically also for a bank abroad.

## The tab Tax Payments

**Owed and paid** lists the tax of every year at whose end a fund was held, the latest on
top, also if none is due. The column **Tax of** says whose it is: each securities account
at a bank in Germany, which takes its tax in January, has a line of its own, and each tax
return has one for all securities accounts abroad together. A line names the year of the
base rate and the one in which the tax is paid, the tax that is owed, what was paid of it
and what is still open. What was paid too much for one security lowers no other tax, so
that can be more than the difference of the two.

- What cannot be calculated, because a price or a base rate is missing, is left out of the
  sums. Where nothing else is in a sum, a dash stands in its place.
- The year that is not over is calculated as if it ended today, and no payment can be
  added to it yet.

**Paid from** lists the payments of a line by the cash account they were booked in, with
the sum of each account and the references. A tax can have been paid from several
accounts, also at another bank than the one of the line.

**Suggestions** is shown if there are [any](#suggested).

**All tax payments** lists every tax and tax refund of the file, the latest on
top, and each deposit and withdrawal that was added as a payment. The column
**Was for the Vorabpauschale of** says what it was for, and how that came there:
**automatic**, **by hand** or **with the tax return**. **For other taxes** is what is
left. **Assign** or **Change** opens the window of the payment, with its parts and their
amounts.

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

Each line of the tab **Tax Obligations**, and in the tab **Tax Payments** each one under
**Owed and paid** and **All tax payments**, has a field **Remark** at its end, for example
for the reason why a bank took another amount. A remark changes no figure and settles
nothing in the tab **Checks**.

- It belongs to a securities account in a year, to one of its securities in that year, to
  the tax return for a year, or to a payment.
- A securities account at a bank in Germany has a line in both tabs. Both show the same
  remark, and it can be changed in either of them.
- A remark that is longer than its field is shown in full while the pointer is on it.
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
- The tax that a sale or a dividend contains is not listed here.
