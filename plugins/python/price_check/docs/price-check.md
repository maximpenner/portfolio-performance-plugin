# The plugin `price_check`

The plugin lists for every security of the file how complete its prices are:
how many prices each year has, the largest gaps between two prices, how old
the last price is, and where prices are missing while shares were held. It
changes nothing: prices are added in Portfolio Performance (PP), by the feed
of the security, by an import or by hand. It has unit tests and was tried in
PP with two of the test files of this repository, see
[testfiles.md](../../../../docs/testfiles.md), but with no other file of PP yet.

## The page

Every security of the file is listed, whatever is selected in PP: also one
that is inactive, and one without transactions. The securities are in the
order of their names. Every table can be sorted by a click on a heading.

- **Overview**: at the top the number of securities, the number of prices of
  all of them together, and the number of securities with missing prices.
  Below, a table with a line per security: the shares held
  today, the number of prices, their average per year, the day of the first
  and of the last price,
  the days since the last price, the largest gap with the days of the two
  prices around it, and the number of long gaps.
- **Missing Prices**: a line for every security with missing prices, with
  what is missing, or one sentence if nothing is.
- **Prices per Year**: a line per security with the number of its prices,
  their average per year, and a column per year, the latest year first, from
  the first year in which a security has a price or a red 0 to the last such
  year. A cell of a year has the number of prices of the year. It is
  empty for a year without a price, and a red 0 if shares were held on more
  than 7 days of that year.
- **Long Gaps**: the long gaps of all securities in one table, the longest
  first: the security, the day of the price before the gap, the day of the
  next price, the days from the one to the other, and whether shares were
  held in the gap. Of a security with more than 10 long gaps, the 10 longest
  are listed.

A file without securities gets one sentence instead of the tabs.

## The figures

| Figure | What it is |
|---|---|
| Price | A day that has a price: every day of the historical prices, and the day of the price that PP fetched last. The two on the same day are one price. |
| Average per year | How many prices a year has on average from the first price to the last: the 365.25 days of a year, divided by the average gap. That is the number of gaps, one less than the number of prices, divided by the days from the first price to the last, times 365.25. About 250 for a price on every trading day, 52 for one price a week, 12 for one a month. A security with fewer than two prices has none. |
| Days since last price | From the day of the last price to the day the plugin is run. 0 for a price that is dated later. |
| Gap | The time from one price to the next, in days: 1 for two days in a row, 3 from a Friday to the Monday after it. |
| Largest gap | The longest gap of the security. Of several that are equally long, the latest. |
| Long gap | A gap of more than 7 days. Public holidays close an exchange for a few days at most, so a longer gap means that prices are missing. |
| Shares held | The shares of the security in all securities accounts together, counted from the transactions up to the day the plugin is run. |

The shares are booked in the order of the plugin `sanity_check`: by day, and
within a day what comes in before what goes out. A day counts as a day with
shares if it ends with shares. Shares that are bought and sold on the same
day are held on no day, and the day of the last sale is a day without shares.
A transfer from one securities account into another changes nothing.

## What is missing

Prices are missing in four cases. The tab **Missing Prices** names each one that applies:

| Case | When | The tab says |
|---|---|---|
| No prices | The security has no price at all, with or without shares. | "No prices." or "No prices, although you held shares." |
| At the start | The first shares came more than 7 days before the first price. | the day the first shares came and the day of the first price |
| In between | A day between the two prices of a long gap ended with shares. | how many long gaps have shares |
| At the end | A day more than 7 days after the last price ended with shares. | the day of the last price, and the day the last shares left if there are none today |

A security that never had shares has nothing missing unless it has no price:
its gaps and the age of its last price are listed, but they change no value.

A year without a price gets its red 0 in **Prices per Year** if more than 7
of its days ended with shares, in one period or in several. The running year
counts its days up to the day the plugin is run, so a new year is not marked
in its first week. A year with a red 0 always belongs to one of the four
cases.

PP itself values a day without a price at the last price before it, a day
before the first price at the first price, and a security without prices at
zero. Where prices are missing, the value PP shows for the shares is therefore
an old one, or none.

## An example

A fund with historical prices on five days, a price fetched last, and three
transactions. The plugin is run on 2024-06-30.

| Day | What |
|---|---|
| 2023-12-20 | 10 shares bought |
| 2024-01-02, 2024-01-03, 2024-01-05, 2024-01-19 | historical price |
| 2024-01-19 | 10 shares sold |
| 2024-03-28 | historical price |
| 2024-06-03 | 4 shares bought |
| 2024-06-21 | the price fetched last |

- **Prices**: 6, all of them in 2024. The first is of 2024-01-02, the last of
  2024-06-21, which is 9 days before 2024-06-30. From the first to the last
  are 171 days with 5 gaps: 5 / 171 × 365.25 = 10.7 prices per year on
  average.
- **Gaps**: 1, 2, 14, 69 and 85 days. The largest is the one of 85 days, from
  2024-03-28 to 2024-06-21. Three gaps are long.
- **Shares**: held from 2023-12-20 to 2024-01-18, and from 2024-06-03 on: 4
  today. 2024-01-19 ends without shares.
- **Shares in the long gaps**: the gap of 14 days, from 2024-01-05 to
  2024-01-19, has shares on every day in it. The gap of 69 days, from
  2024-01-19 to 2024-03-28, has none. The gap of 85 days has shares from
  2024-06-03 on. Two long gaps have shares.
- **What is missing**: at the start, because 2023-12-20 is 13 days before the
  first price; in between, because of the two long gaps with shares; at the
  end, because shares are held and the last price is 9 days old.
- **Prices per Year**: 6 for all years, 10.7 on average, 6 for 2024 and a
  red 0 for 2023: the year has no price, and 12 of its days ended with shares.

## What is not covered

- The prices themselves are not looked at: a price of zero, a price in the
  wrong currency and a price from before a share split are not found.
- The exchange rates of the currencies are not listed. They have days
  without a rate as well.
- The trading days of an exchange are not known. A gap counts every day of
  the calendar, and 7 days is a limit for securities that are traded every
  working day. A security with a price per week or per month has long gaps
  only, and the table of the long gaps lists its 10 longest.
- The limit of 7 days and the number of gaps listed are fixed: the page has
  no field for them.
- The shares are those of all securities accounts together: which account
  holds them makes no difference.
- A share split and any other event that changes the number of shares
  without a transaction are not known to the plugin.
- A transaction dated after the day the plugin is run is left out, and a
  price dated after that day counts like every other price.
- Within a day shares come before they go, as in `sanity_check`. A sale that
  took place before the purchase of the same day is booked after it.
- In PP the plugin was looked at with two test files, one in the light and one
  in the dark theme. Their securities have a few prices per year: long gaps
  with shares, and a last price that is old. A security without prices, shares before the first
  price and a file with many securities are covered by the unit tests only.

## Where it is in the code

`plugins/python/price_check/`:

| File | Content |
|---|---|
| `calculating/holdings.py` | The shares of each security, and the periods in which they were held. |
| `calculating/coverage.py` | The figures of one security: its days with a price, the prices per year and their average, the gaps, what is missing, and the years that get a red 0. The limit of 7 days and the number of gaps listed are set here. |
| `calculating/__init__.py` | The figures of all securities together: the order, the sums, the years, and the long gaps of all. |
| `rendering/` | `page.py` for the page and its tabs, `overview_tab.py`, `missing_tab.py`, `years_tab.py` and `gaps_tab.py` for one tab each, `cells.py` for a number, an average and a day as a cell of a table, `labels.py` with every text, `page.css` for the sentences of the missing prices and the long names of columns in the overview, which may take several lines. |

The order of the transactions and the shares a transaction moves are in
`plugins/shared/python/calculate/`, shared with other plugins.
