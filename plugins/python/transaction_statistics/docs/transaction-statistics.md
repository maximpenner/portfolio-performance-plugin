# The plugin `transaction_statistics`

Shows when and how much money came in and went out. One kind of booking is looked at
at a time; at first these are the withdrawals, or the next choice in the list that the
file has bookings of.

## What can be shown

| Choice | What belongs to it |
|---|---|
| **Withdrawals** | withdrawals |
| **Deposits** | deposits |
| **Deposits and withdrawals** | both: all money that came into the portfolio from outside or left it |
| **Purchases**, **Sales** | with fees and taxes, as the money left or reached the cash account |
| **Dividends** | as they were paid out, after taxes |
| **Interest** | interest received, after taxes, and interest charged |
| **Fees** | fees and refunds of fees, and the fees within a purchase, a sale or another transaction |
| **Taxes** | taxes and tax refunds, and the taxes within a sale, a dividend or another transaction |
| **Deliveries** | deliveries into a securities account and out of it, with the value they were booked with. No money was moved. |

Transfers between the accounts of the file, of money and of securities, are in none of them:
nothing came in or went out.

There is no choice for everything together. The same money can be in two of them: the fee
within a purchase is part of the purchase and is a fee.

Above the choice is the time filter, and below it the one of an account: a cash account or, for
deliveries, a securities account. Every figure and every tab follows all three.

## The figures and the tabs

Above the tabs are the number of bookings and their total, below zero if more went out than came
in, and the median, the average and the largest of their amounts without a sign. Half of the
bookings are below the median and half are above it.

| Tab | Content |
|---|---|
| **Over Time** | A bar for each month, quarter or year: what came in above zero, what went out below it. Below the bars a line with everything since the start of the period, added up. A file that covers more than three years starts with a bar per year, others with one per month. |
| **Histogram** | How many bookings are in each range of amounts. |
| **Largest** | The 25 largest bookings, each with its [reference](../../../../docs/references.md) for **Fuzzy Search**. |
| **Rhythm** | The number of bookings, or their amounts without a sign, for each month of the year, day of the month and day of the week. Below them a histogram of the days from one booking to the next. |
| **Calendar** | A line for each year with a booking, a column for each month. In each cell what came in and went out, added up: blue above zero, orange below it, and the stronger the more money. |

## How it is calculated

- **Currencies**: every amount is converted into the currency of the file, at the exchange rate of
  its day or the last one before.
- **The ranges of a histogram** begin at zero and are equally wide: 1, 2, 5, 10, 20, 50 and so on,
  so that there are at least six. If the largest figure is more than ten times the median, the
  ranges begin at these numbers instead, and get wider and wider: 200 to 500, 500 to 1,000, 1,000
  to 2,000. An amount at the limit of two ranges belongs to the upper one.
- **Days from one booking to the next**: several bookings on one day count as one.

## An example

Five withdrawals:

| Day | Amount |
|---|---|
| 2024-01-31 | 300 |
| 2024-02-29 | 300 |
| 2024-03-28 | 500 |
| 2024-03-28 | 40 |
| 2025-01-31 | 360 |

- **Above the tabs**: 5 bookings, a total of −1,500, a median of 300, an average of 300 and a largest one of 500.
- **Over Time**, by year: −1,140 in 2024 and −360 in 2025. The line goes from −1,140 to −1,500.
- **Histogram**: 500 is less than ten times the median, so the ranges are equally wide. 500 / 6 is 83, and
  the next round number below it is 50: one booking from 0 to 50, two from 300 to 350, one
  from 350 to 400 and one from 500 to 550.
- **Days from one booking to the next**: 29, 28 and 309. The last one is more than ten times the
  median of 29, so the ranges get wider: two from 20 to 49, none from 50 to 99 and from 100 to 199, and one from
  200 to 499.
- **Rhythm**: two bookings on the 28th of a month, one on the 29th and two on the 31st.
- **Calendar**: −300, −300 and −540 in January, February and March 2024.

## What is not covered

- What a withdrawal was for is not known. The plugin has no categories, and it does not look at the notes.
- The balance of an account is not shown, and neither is what the money was worth in the prices of
  today.
- An amount in a currency without an exchange rate into the one of the file is left out, and the currency is named.
- A day of the month that not every month has, such as the 31st, can have fewer bookings for this reason alone.
- At most 1,200 bars are drawn over time, the last ones, and a notice says so.
- What is chosen is not kept when the page is left.
- The script that fills the page has no tests; the one that calculates has.

## Where it is in the code

`plugins/python/transaction_statistics/`:

| File | Content |
|---|---|
| `calculating/__init__.py` | The group, the sign, the account and the amount in the currency of the file of every booking. |
| `calculating/statistics.js` | Runs in the page: picks the bookings that are chosen, and calculates what the tabs show. The limits of the histograms are set here. |
| `rendering/` | `page.py` for the page and the data for its scripts, `page.js` for the charts, the calendar and the table, `labels.py` with every text and with what belongs to each choice, `page.css` for the colors of the calendar. |

The exchange rates, the fees and taxes within a transaction and the references are in
`plugins/shared/python/calculate/`, shared with other plugins.
