# The plugin `changes_since_start`

The plugin compares the transactions of the file with those it had when it
was opened in Portfolio Performance (PP), and shows what is different.

## The page

- At the top: when the file was opened, and how many transactions are new,
  deleted and changed since then.
- **New** and **Deleted**: one line per transaction. They can be sorted by a
  click on a heading.
- **Changed**: one line for each difference in a transaction, with the value
  before and now. The first of its lines names the transaction, as it is now.

A list without an entry is left out, and every list has the latest
transaction on top.

## What it compares with

When a file is opened, PP puts a copy of its transactions aside, together with
the names of the securities and accounts. The copy is kept in memory until the
file is closed and is never written to a file. So the page

- shows every change since the file was opened, whether the file was saved in
  the meantime or not, also what an import or an investment plan has added,
- starts over when the file is closed and opened again,
- does not use the backup PP writes next to the file when it opens it. That
  one has the same transactions.

## Rules

- A transaction is known by the identifier (`uuid`) PP has given it. It stays
  the same whatever is changed in the transaction.
- Compared are the type, the date and time, the security, the shares, the
  amount, the amount received, the fees, the taxes, the gross value, the
  accounts, the ex-date, the note and the source. The time of the last change
  that PP stores is not compared: something that was changed and changed back
  is not in the list.
- A purchase, a sale and a transfer are one transaction each, although PP
  books them in two accounts.
- A security or an account that got another name is the same one, and its
  transactions are not changed.

An example: a purchase of 10 shares for 505 EUR, 5 EUR of it fees, was
entered as 504 EUR with fees of 4 EUR. After it was corrected, the page shows
one transaction under **Changed** with two lines:

| What | Before | Now |
|---|---|---|
| Amount | 504.00 EUR | 505.00 EUR |
| Fees | 4.00 EUR | 5.00 EUR |

## What is not covered

- If a transaction is moved to another account, PP deletes it and makes a new
  one. The page then shows a deleted and a new transaction, not a changed one.
  The same happens if a purchase is turned into a delivery or the other way
  round.
- Only transactions are compared, not prices, master data, taxonomies or
  settings.
- Nothing can be undone from the page: PP lets a plugin only read.
- What was changed before the file was opened is not known. The comparison
  with another file is not possible either.

## Where it is in the code

In `plugins/python/changes_since_start/`:

| File | What it does |
|---|---|
| `parsing/opening.py` | The file as it was when it was opened, from the section `atOpening` of the [input](../../../../docs/api/input.md#atopening). |
| `calculating/changes.py` | What is new, deleted and changed, and which fields differ. |
| `rendering/page.py` | The page as a whole. |
| `rendering/tables.py` | The lists, and each kind of value as text. |
| `rendering/labels.py` | Every text of the page. |

PP puts the copy aside in `input/FileAtOpening.java`.
