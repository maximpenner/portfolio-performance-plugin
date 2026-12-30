# References to transactions

A reference is a short code that stands for one transaction, for example
`ppta-3f9a2c71`. It can be written into any note in Portfolio Performance
(PP). The plugins find it there and know which transaction is meant.

## Using one

1. Open `all_transactions` or `search_transactions`. The last column of the
   table, **Reference**, has the code of every transaction. It is also in the
   details of the timeline of `all_transactions` and in the tables of
   `sanity_check`.
2. Click the code: it is copied, and the button is green for a moment.
3. In PP, paste it into the note of another transaction. Other text can stand
   before and behind it, and a note can have several references.

A plugin cannot write into a file of PP, so the last step is done by hand.

## What the plugins do with it

| Plugin | Does |
|---|---|
| `all_transactions` | says below the note, and in the details of the timeline as **Refers to**, which transaction is meant |
| `search_transactions` | finds a reference wherever it is: the transaction itself and every note that names it. The start of the code is enough. |
| `sanity_check` | lists the notes with a reference that leads nowhere, or that fits more than one transaction |
| `taxes_germany` | adds a payment to what it was for: the Vorabpauschale of a security in a year, a sale, or a dividend or interest of a bank abroad. It can be a tax, a tax refund, a deposit or a withdrawal, or a part of one. The reference is typed into the page of the plugin, not into a note, see [tax-payments.md](../plugins/python/taxes_germany/docs/tax-payments.md#by-hand). While the pointer is on a reference, a box shows the transaction |

## The form

```
ppta-  and the first 8 signs of the uuid of the transaction, without hyphens
```

- PP gives every transaction a uuid when it is made, saves it in the file and
  never changes it. A number counted from the first transaction on would not
  last: it changes when an older transaction is added or deleted.
- If two transactions of a file have the first 8 signs in common, both get as
  many more as it takes to tell them apart. That is rare: a file with 10,000
  transactions has such a pair with a chance of about 1 %. A short code noted
  before the second transaction existed then fits both, and `sanity_check`
  says so.
- Upper and lower case make no difference. A letter or digit directly before
  `ppta-` makes it another word, and so does one directly behind the code.
- A purchase, a sale and a transfer are one transaction with one reference,
  although PP books them in two accounts.

## In the code of a plugin

Python, from `plugins/shared/python/`:

```python
from calculate import References
from render import copy_text

references = References(document.transactions)      # always all of the file

code = references.code_of(transaction)             # "ppta-3f9a2c71"
cell = copy_text(code)                             # a button that copies it

for reference in references.found_in(transaction.note):
    reference.code                                 # in lower case, whatever the note has
    reference.transaction                          # the one that is meant, or None
    reference.transactions                         # none, or several, if it is not clear
```

JavaScript, from `plugins/shared/javascript/`: `ppReferences.codesOf(transactions)`
returns the code of each transaction, `ppRender.copyText(code)` the button. A
function that finds references in a text exists in Python only.

The codes are made in two places, `calculate/references.py` and
`calculate/references.js`, which must stay alike.

## What is not covered

- PP itself does not know references: a click on one in PP does nothing.
- Only the notes of transactions are looked at, not those of securities and
  accounts.
- A transaction that is deleted and entered again, or imported again, has a
  new uuid. References to the old one lead nowhere, which `sanity_check`
  lists.
- Copying was tried in PP on Linux only.
