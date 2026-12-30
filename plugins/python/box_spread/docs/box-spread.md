# The plugin `box_spread`

The plugin calculates the conditions of a loan that is taken by selling a box
spread: what is received, what is paid back, and which interest rate per year
that is. It uses nothing of the file open in Portfolio Performance (PP); the
conditions are entered in its page. It is not advice of any kind.

## The loan

A box spread is four options on the same underlying with the same expiry,
which together pay a fixed amount at expiry, whatever the price of the
underlying is then: the difference of the two strike prices. Whoever sells
the box receives its price now and pays that fixed amount at expiry. That is
a loan, and the difference of the two amounts is the interest.

The page starts with an example, whose figures are made up:

| Condition | Example | Meaning |
|---|---|---|
| Upper strike | 5,200 | the higher of the two strike prices, in points |
| Lower strike | 4,200 | the lower one |
| Multiplier | 10 | what one point is worth in money |
| Fees | 6 | of the whole trade, in money |
| Currency | EUR | of the multiplier and the fees; shown behind every amount |
| Start | 2027-01-15 | the day the amount is received |
| Expiry | 2027-06-18 | the day the amount is paid back |
| Fill price | 987.5 | the price the box is sold for, in points |
| Price step | 0.1 | the table also shows one step below and one above the fill price |

## The calculation

```
paid back at expiry    = (upper strike - lower strike) x multiplier
received at the start  = fill price x multiplier - fees
interest               = paid back - received
days                   = from the start to the expiry, as the calendar counts them
interest rate per year = (paid back / received) ^ (365 / days) - 1
```

The rate is an effective rate: interest on interest, and a year of 365 days.
Other calculators show the simple rate, interest / received x 365 / days,
which is a little lower: 3.146 % for the example. With the example:

```
paid back  = (5,200 - 4,200) x 10             = 10,000.00
received   = 987.5 x 10 - 6                   =  9,869.00
interest   = 10,000 - 9,869                   =    131.00
days       = 15 January to 18 June 2027       =    154
rate       = (10,000 / 9,869) ^ (365 / 154) - 1 = 3.175 %
```

The same the other way round gives the fill price for a rate:

```
received    = paid back / (1 + rate) ^ (days / 365)
fill price  = (received + fees) / multiplier
```

## The page

- **Conditions**: the nine fields above. Every figure of the page follows
  them at once, while typing. Figures are entered the way PP writes them in
  its language; the two days are date fields of the browser.
- **Loan**: the days, what is received, what is paid back, the interest and
  the interest rate per year.
- **One price step down and up**: the same for a fill price one step lower
  and one step higher. A lower fill price is a higher rate.
- **Fill price for an interest rate**: the fill price for each rate from 0 %
  to 3 %, one point every 0.02 %, and a level line at the fill price entered.
  Where the two cross is the rate of the loan. If that rate is outside 0 % to
  3 %, the range is widened to the next whole percent.
  The axes are the interest rate per year in percent and the fill price in
  points.

If the conditions are no loan, the page says so and shows no figures: a field
other than the currency is empty or cannot be read, the upper strike is not above the lower one, the
expiry is not after the start, or the fees are as high as what the box is
sold for.

What is entered is kept, see
[Keeping what is entered](../../../../docs/api/plugin.md#keeping-what-is-entered). It is
one set of conditions, whatever file is open in PP. **Reset state** brings
the example back.

## What is not covered

- One box only: the amounts are those of a multiplier, not of a number of
  contracts.
- The currency is a text that is shown behind the amounts. Nothing is
  converted, and the page does not know whether it is a currency.
- Taxes, margin and the day on which money actually moves after the trade and
  after the expiry.
- A year has 365 days, also in a leap year.
- The two days are shown in the language of the system, not of PP: the browser
  draws the date fields.
- The table cannot be sorted: its order is part of what it says.
- The chart is drawn with wider steps if it would have more than 500 of them,
  which is a range of rates above 10 percent.

## Where it is in the code

In `plugins/python/box_spread/`:

| File | What it does |
|---|---|
| `calculating/conditions.py` | What the conditions are, and the example the page starts with. |
| `calculating/loan.js` | All of the arithmetic: the days, the loan at a fill price, the fill price for a rate, the figures of the chart. Runs in the page. |
| `rendering/page.py` | The page as a whole: the conditions, the loan they are, and a chart. |
| `rendering/conditions.py` | The fields. |
| `rendering/loan.py` | The tiles and the table, with empty cells. |
| `rendering/curve.py` | The chart, without figures. |
| `rendering/loan_cells.py` | The cells, and the data handed to the script. |
| `rendering/loan_cells.js` | Reads the fields, has `loan.js` calculate, writes the cells and the chart. |
| `rendering/loan_cells.css` | Keeps a figure and its unit in one line. |
| `rendering/labels.py` | Every text of the page. |

Writing and reading figures in the language of PP and keeping what is
entered is done by `plugins/shared/web/pp-fields.js`, shared with other
plugins.

The Python part has unit tests. What the scripts of the page write into its
cells is tested with the example above, and so are the rates of the chart; these
tests need `node` or `gjs` and are skipped without them. Keeping what is entered
has none.
