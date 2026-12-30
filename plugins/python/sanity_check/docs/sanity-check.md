# The plugin `sanity_check`

The plugin goes through every transaction of the file and lists what cannot
be, and what can be but is worth a second look. It changes nothing: it only
names the transactions, which are then corrected in Portfolio Performance
(PP). It has unit tests and was tried with the test files of this repository,
see [testfiles.md](../../../../docs/testfiles.md), but with few other files of PP yet.

## The page

At the top: how many transactions were checked, and how many errors and
warnings were found. Below, one section per check, the checks that found
something first. The line of a section has the name of the check, how many
transactions it found, and whether it is an error or a warning. The sections
are closed; a click on the line opens one. It then shows what the check looks
for and a table of the transactions it found, each with what is wrong and
with its [reference](../../../../docs/references.md). The table has the latest transaction on
top and can be sorted by a click on a heading.

All transactions of the file are checked, whatever is selected in PP.

## The checks

An **error** is something that cannot be. A **warning** can be right.

| Check | Kind | Finds |
|---|---|---|
| Something is missing | Error | A transaction without something its type needs, see the table below. |
| Refers to something that is not in the file | Error | A transaction that names a security, a securities account or a cash account that the file does not have, for example a transfer to an account that was deleted. |
| Transfer to the same account | Error | A transfer that leads to the account it comes from. |
| Figure below zero | Error | Shares, an amount, a fee, a tax or a gross value below zero. |
| Currency does not fit the cash account | Error | An amount in another currency than the cash account it is booked in. For a transfer between cash accounts also what arrives: without an amount of its own, that is what was sent. |
| Fees and taxes above the amount | Error | A purchase or an inbound delivery whose fees and taxes together are more than its amount, which contains them. |
| More shares leave than are held | Error | A sale, an outbound delivery or a transfer of more shares than the securities account holds at that moment. |
| Dividend before the first shares | Warning | A dividend for a security of which no share had come into any securities account by that day. |
| Possibly entered twice | Warning | Transactions of one day that are the same in type, security, accounts, shares and amount. The time of day does not count. Each of them is listed. |
| In the future | Warning | A transaction dated after the day the plugin is run. |
| Amount of zero | Warning | A transaction with an amount of zero that is not a delivery or a transfer of shares. |
| Reference that leads nowhere | Warning | A note with a [reference](../../../../docs/references.md) to a transaction that the file does not have, or that fits more than one. |

What a transaction needs:

| Type | Needs |
|---|---|
| Buy, Sell | security, shares, securities account, cash account |
| Delivery (inbound), Delivery (outbound) | security, shares, securities account |
| Securities transfer | security, shares, securities account, securities account it leads to |
| Cash transfer | cash account, cash account it leads to |
| Dividend | security, cash account |
| all others | cash account |

Shares of zero count as missing. A part that is not in the file is listed by
the second check and not as missing.

## How the shares are counted

The transactions that move shares are booked one after the other, from the
first of the file on, and the shares of every security in every securities
account are added up: a purchase and an inbound delivery add, a sale and an
outbound delivery subtract, a transfer subtracts in one account and adds in
the other.

The order is the one of the plugin `taxes_germany`: by day, and within a day what
comes in, then the transfers, then what goes out; see
[tranches.md](../../taxes_germany/docs/tranches.md#how-the-transactions-are-booked). A
sale is therefore not reported because it was entered without a time of day on
the day of the purchase.

A transaction that takes more shares than there are is listed with the shares
the account held before and the shares that are missing. The sum then stays
below zero, as PP counts it too, and a later purchase is first used up by
it. Until then every further share that leaves is missing as well.

## What is not covered

- Cash accounts may go below zero: an overdraft and a loan against
  securities are real. They are not checked.
- Prices are not looked at: a purchase at a hundred times the price of the
  day is not found.
- Within a day, shares always come before they go. A sale that really took
  place before the purchase of the same day is not found.
- A dividend that was paid after the last share was sold is not found: it is
  paid some days after the day that counts, and that day is often not in the
  file.
- Two transactions that are the same in everything that is compared can both
  be right, for example two executions of one order. They are a warning.
- Share splits and other events that change the number of shares without a
  transaction are not known to the plugin.
- What PP calculates is not compared. The plugin `taxes_germany` compares the
  shares at the end with those PP counts.
- A transaction that refers to something that is not in the file was tried
  with made-up input only, not with a damaged file of PP.
- For the test files, `testfiles_pp/verify.py` checks that the page says
  that nothing was found, and for `impossible.xml` that it does not say so.
  Which transactions the page lists is not checked there. For
  `impossible.xml` they are two: the sale of 15 shares where 10 are held, and
  the transfer of 6 where 3 are held.

## Where it is in the code

`plugins/python/sanity_check/`:

| File | Content |
|---|---|
| `calculating/finding.py` | The checks, their kind, and what a finding holds. |
| `calculating/form.py` | The checks of one transaction by itself: what its type needs, same account, figures below zero, currencies, fees and taxes, the future, an amount of zero. |
| `calculating/holdings.py` | The checks that need the transactions before: shares that leave, and dividends. |
| `calculating/duplicates.py` | Transactions that are the same. |
| `calculating/notes.py` | References in the notes. |
| `rendering/` | `page.py` for the page and the section of a check, `findings.py` for the table of a check and what is wrong with a transaction, `labels.py` with every text. |

The order of the transactions, the shares a transaction moves and the
references are in `plugins/shared/python/calculate/`, shared with other
plugins.
The cells of a transaction are those of
`plugins/shared/python/render/transaction_cells.py`, shared with the other
Python plugins that list transactions. A part of a transaction that is not in
the file is found by the parser: `dangling` in
`plugins/shared/python/parse/model.py`.
