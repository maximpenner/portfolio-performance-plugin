# The plugin `search_transactions`

The plugin searches every cell of every transaction while a word is typed,
leaves only the transactions of a period and of some types, and adds up the
amounts of what it found. Its table has the columns of the one of
`all_transactions`, in another order, and **Source**.

## The Time Filter

- **From** and **To** are a day and a time, to the minute. At first they are
  the day of the earliest transaction at 00:00 and the day of the latest one
  at 23:59, so that all transactions are shown.
- **Maximize time range** puts both ends back there with one click.
- Both ends are included: a transaction at 09:30:45 is in a period that ends at
  09:30.
- The time is typed as the table shows it, `09:30`; `9:30`, `9.30` and `930`
  are the same. Without a time, or with one that cannot be read and is red, all
  of the day is included. Without a day, the period has no limit on this side.
- Most transactions have no time of day. They are at 00:00 of their day.
- If the period ends before it begins, the fields are red and nothing is
  found.
- The two filters and the words hold together: what is shown, counted and
  added up is in the period, is of a type that is checked, and has every word.

## The Type Filter

- There is a checkbox for every type of transaction that occurs in the file, in
  a fixed order and with the name the column **Type** has. At first all are
  checked.
- **All** checks every box and **None** clears them. For a single type: **None**,
  then its box.
- With no box checked nothing is found, and the page says so.

## The sums

- The fields **Sum of Amount** cannot be changed. They are the sum of the
  column **Amount** over all transactions found, also over those that are not
  listed yet.
- Amounts in different currencies are not added: there is one field for each
  currency in which the file has transactions, the one of the file first.
- An amount has no sign, so money in and out is added alike: 100 EUR paid in
  and 100 EUR paid out are 200 EUR. With only one box checked in the Type
  Filter, such as **Dividend**, the sum is of one kind.
- Of a transfer into another currency, what was sent is added, not what
  arrived.
- Only this column has a sum, because it has a figure in every row. Shares,
  fees and taxes are empty in some.

An example: with a purchase of 505.00 EUR, a dividend of 7.50 EUR and a fee of
108.00 USD in the period, the fields show 512.50 EUR and 108.00 USD. After
"dividend" was typed they show 7.50 EUR and 0.00 USD.

## How it searches

- A transaction is found if every word typed occurs in it, in any column.
  Upper and lower case and accents make no difference.
- A quarter of the signs of a word may differ: one in a word of four to seven
  signs, two in one of eight to eleven, three in one of twelve to fifteen, and
  so on. A shorter word must be exact. Two swapped letters count as two signs, so
  "divdiend" finds "dividend" but "fnud" does not find "fund". The library
  Fuse.js looks for these words.
- A word with a digit must be exact and is looked for by the plugin itself:
  Fuse.js would also find 2001 for 2021.
- The column with the [references](../../../../docs/references.md) is looked at
  only for a word that starts with `ppta-`: another word or a number does not
  mean the signs of a code. The start of a code is enough.
- Rows that have every word as typed come first, then those in which one word
  differs, then those with two, and so on. By how many signs a word differs
  makes no difference. A click on a heading sorts by that column.
- The first 300 rows are shown until all are asked for.

## What is not covered

- Only what is in the table is searched, not the ISIN of a security, for
  example.
- The types of transactions are searched by their English names, whatever the
  language of PP: "Buy" finds a purchase, "Kauf" does not.
- The field has to be clicked first: after a click on the plugin the keyboard
  still belongs to the sidebar.
- The word typed and both filters are back at their start when the page is
  opened again.
- The two days are shown in the language of the system, not of PP: the browser
  draws the date fields.
- With 5,000 rows a search took 0.1 to 0.6 seconds. After a search of more than
  0.05 seconds the next one waits until nothing was typed for 0.2 seconds.
- The plugin has no unit tests. It was tried by hand, outside of Portfolio
  Performance (PP) with 5,000 rows and in PP with the test files. The filters
  and the sums were compared with small examples counted by hand.

## Where it is in the code

In `plugins/javascript/search_transactions/`:

| File | What it does |
|---|---|
| `calculating/search.js` | Which rows match what was typed. |
| `calculating/period.js` | The days the time filter starts with, and which rows are in the period. |
| `calculating/types.js` | Which types the rows have, and which rows are of the types checked. |
| `calculating/sums.js` | The sum of a column, one for each currency. |
| `calculating/sorting.js` | The matches in the order of a column. |
| `rendering/formats.js` | Numbers and dates the way PP writes them. |
| `rendering/rows.js` | A transaction as a row: its cells, and what they are searched and sorted by. |
| `rendering/page.js`, `rendering/page.css` | The type filter, the search field, the sums, how many rows match, and the table. |

The time filter is `<pp-period>` of `plugins/shared/web/`, which `progression` uses
as well.
