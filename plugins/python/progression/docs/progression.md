# The net worth over time: the plugin `progression`

The plugin draws the net worth of the file on every day of a period, at first
from the first to the last transaction. Arrows and lines show the highest and
the lowest point, the largest drawdown and the longest time until a top was
reached again. A second line is the exponential curve that comes closest to the
net worth, with its gain per year.

The net worth is calculated as in the plugin `nw_in_fiat_and_assets`: all cash
accounts, and all securities at their price of the day. The rules, and how they
were compared with Portfolio Performance (PP), are in
[its document](../../nw_in_fiat_and_assets/docs/nw-in-fiat-and-assets.md#what-is-calculated).

## The Time Filter

It is the one of `search_transactions`, described in
[its document](../../../javascript/search_transactions/docs/search-transactions.md#the-time-filter).

A point of the chart is the net worth at the end of its day. It is shown if this
moment, 23:59, is in the period. A time in **From** therefore changes nothing,
and with a time before 23:59 in **To** the chart ends one day earlier.

The period can also be entered in the chart: dragging with the left mouse button
zooms in to some of its days, dragging with the middle one moves on to other days,
and a right click shows all days again, like **Maximize time range**. The fields of
the filter follow.

What is marked and the exponential curve are worked out from the days of the
period, however it was entered. A top before it is ignored. While the chart is
moved, the marks and the curve stay as they are; they follow when the button is
released.

## What is marked

- **Highest point** and **lowest point**: of several days with the same net worth
  the first one.
- **Largest drawdown**: the largest fall from a top to a later day, in percent of
  the top. A top is a net worth that was not exceeded before in the period, and a
  fall goes on until the top is reached again, also if there is a rise in between.
  The arrow stands at the day of the lowest value and reaches down from the height
  of the top; a dashed line leads there from the day of the top.
- **Longest until a top was reached again**: the days from a top to the first day
  on which the net worth was as high again, or higher. If it stayed at the top
  for some days, the last of them counts.
- **Top not reached again**: only if the net worth is below its top at the end of
  the period, for longer than the longest time until a top was reached again.

Below the chart the same is written with its days and amounts.

### Example

| Day | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| Net worth in EUR | 1,000 | 1,200 | 900 | 1,100 | 1,250 | 1,240 | 1,230 | 1,245 |

- The highest point is day 5, the lowest is day 3.
- The largest drawdown is from 1,200 on day 2 to 900 on day 3: 300 / 1,200 = 25 %.
- The top of day 2 was reached again on day 5, after 3 days.
- The top of day 5 was not reached again. On day 8 this is 3 days ago, which is
  not longer, so it is not marked.

## The exponential curve

It is the curve that gains the same percentage every year:

    height × (1 + gain per year) ^ (days since time 0 / 365)

- **Time 0** is the first day of the period with a transaction. The curve begins
  there and ends with the period.
- **The height** is where the curve is at time 0. It is not zero, because the net
  worth holds what was booked before, and it need not be the net worth of that
  day.
- **The gain per year** is written above the chart, with the name of the curve,
  and below it. A year has 365 days, as in PP.

Height and gain are those with the least squares: the distances between the
curve and the net worth of each day are squared and added up, and no other
exponential curve has a smaller sum. The distances are in money, not in percent,
so days with a large net worth have more influence.

There is no curve, and the line below the chart says so, if

- no day of the period has a transaction,
- there are fewer than three days from time 0 on,
- the net worth is zero or below for the most part, so that the closest curve
  would be too,
- the net worth jumps on the first or on the last day and is level otherwise,
- the gain would be more than 100,000 % per year, which happens only within a
  few days.

### Example

| Day | 1 | 2 | 3 | Sum of the squares |
|---|---|---|---|---|
| Net worth in EUR | 1,000 | 1,001 | 1,003 | |
| Exponential curve | 999.83 | 1,001.33 | 1,002.83 | |
| Distance | 0.17 | −0.33 | 0.17 | 0.17 |
| Curve through the first and the last day | 1,000 | 1,001.50 | 1,003 | |
| Distance | 0 | −0.50 | 0 | 0.25 |

The curve gains 1,001.33 / 999.83 = 1.0015 per day, and 1.0015 ^ 365 = 1.728 per
year: 72.8 %. So few days say nothing about a year; the example only shows how
it is calculated.

## What is not covered

- The gain per year of the exponential curve is not a return: a deposit adds to
  it, and a withdrawal lowers it. For the return see **Performance** in PP.
- The curve is drawn whether or not the net worth looks like one, and it says
  nothing about the time after the period. For a period of less than a year, the
  gain per year is what it would be if it went on like this.
- Deposits and withdrawals are part of the net worth. A withdrawal lowers the line like
  a loss does and can be the largest drawdown; a deposit can make a top that no
  gain has made. PP has a drawdown without them: the widget **Maximum Drawdown**
  of a dashboard.
- A drawdown in percent needs a top above zero. Where debts are as large as
  everything else, there is none.
- What is entered in the time filter is not kept: the plugin starts with all days
  each time it is opened.
- If the first transaction is more than 100 years before the last one, usually
  because of a mistyped year, the chart shows the last 100 years only and says so.
- Where many marks are close together, a text can cover a part of the line. A
  shorter period makes room.

## Where it is in the code

`plugins/python/progression/`:

| File | Content |
|---|---|
| `calculating/__init__.py` | The net worth of each day, calculated by `plugins/shared/python/calculate/`, and the days with a transaction. |
| `calculating/extremes.js` | Which days are in the period, which one is at a place in the chart, and what stands out in them. Runs in the page, because the period is entered there. |
| `calculating/exponential.js` | Time 0, and the exponential curve that comes closest to the net worth from there on. Runs in the page as well. |
| `rendering/page.py` | The page as a whole, and the data its script gets. |
| `rendering/page.js` | Reads the time filter, hands the period, the curve, the marks and the lines to the chart, and writes what is below it. Enters the days into the filter that are shown after zooming in. |
| `rendering/labels.py` | Every text of the page. |

The time filter is `<pp-period>` of `plugins/shared/web/`, and the chart with its
arrows and lines `<pp-chart>`.

The Python part has unit tests, and so have `extremes.js` and `exponential.js`;
their tests need `node` or `gjs` and are skipped without them. `page.js` has
none. It was tried in PP with the files of `testfiles_pp/`.
