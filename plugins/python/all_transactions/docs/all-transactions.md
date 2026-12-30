# The plugin `all_transactions`

The plugin shows every transaction of the file, with or without a security.
It adds nothing up and judges nothing.

## The page

- **Timeline**: one row per type of transaction. A click on an entry shows
  its details.
- **Table**: one line per transaction, the latest on top. It can be sorted by
  a click on a heading. The last column has the
  [reference](../../../../docs/references.md) of the transaction.

If a note has a reference to another transaction, the page says which one is
meant: below the note in the table, and as **Refers to** in the details.

## What is not covered

- The table can be sorted but not filtered; for that there is the plugin
  [search_transactions](../../../javascript/search_transactions/docs/search-transactions.md).
- Types that belong together, like a tax and its refund, share a color on the
  timeline; the row says which one it is.
- With 10,000 transactions the script needs about a second to write a page of
  8 MB, and the page is slow.

## Where it is in the code

In `plugins/python/all_transactions/`:

| File | What it does |
|---|---|
| `calculating/listing.py` | The transactions in their order, with their fees, their taxes and what their notes refer to. |
| `rendering/page.py` | The page as a whole: the two tabs. |
| `rendering/timeline_tab.py`, `rendering/table_tab.py` | One module per tab. |
| `rendering/wording.py` | What a reference in a note stands for, as text. |
| `rendering/labels.py` | Every text of the page. |

The cells, the details and the colors of a transaction are those of
`plugins/shared/python/render/transaction_cells.py`, shared with the other
Python plugins that list transactions.
