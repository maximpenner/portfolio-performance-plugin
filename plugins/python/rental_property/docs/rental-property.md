# The plugin `rental_property`

The plugin calculates what a property earns that is bought with a loan, rented
out and sold again: the loan, the rent, the taxes and the cash flow of each
year, the gain at the end and the return on the equity. It uses nothing of the
file open in Portfolio Performance (PP) but its currency; everything is entered
in its page. The figures are estimates and not advice of any kind.

## The page

The entries are on the left, in five sections, and the results on the right.
Every figure, chart and table follows while something is typed. What is entered
is kept, and **Reset state** puts the example back. The example is made up:

| Entry | Example | Meaning |
|---|---|---|
| Year of purchase | this year | the first year of the table and of the charts |
| Land value | 100,000 | the part of the purchase price paid for the land |
| Building value | 300,000 | the part paid for the building; only it is depreciated |
| Real estate transfer tax, notary and land register, agent's fee | 5 %, 2 %, 3 % | the purchase costs, in percent of the purchase price |
| Equity | 100,000 | what is not borrowed |
| Living area, rent per m² and month | 100, 12 | the rent without the service charges of the tenant |
| Upkeep per year | 1 % | costs the tenant does not pay, in percent of the purchase price |
| Depreciation per year | 2 % | of the building and its part of the purchase costs |
| Marginal tax rate | 42 % | the tax on each further unit of income |
| A loss lowers other taxes | Yes | whether a loss of a year is set off against other income |
| Borrowing rate, initial repayment | 3.5 %, 2 % | together the payment, which stays the same |
| Fixed interest period | 15 years | at its end the property is sold and the loan paid back |
| Payments | Monthly | how often interest is calculated and a payment is made |
| Changes per year: rent, upkeep, property value | 1 %, 1 %, 1 % | from the second year on |

The results have four tiles (gain, return on equity per year, cash flow per
month in the first year, loan payment per month) and six tabs: **Summary** with
every key figure, **Property** (value and remaining debt), **Loan** (interest
and repayment of each year), **Income and Expenses**, **Cash Flow**, and
**Year by Year** with a table of all years and their sums.

## The calculation

```
purchase price   = land value + building value
purchase costs   = purchase price x (transfer tax + notary + agent's fee)
total cost       = purchase price + purchase costs
loan             = total cost - equity
payment per year = loan x (borrowing rate + initial repayment)
```

Each month (or each year, with yearly payments) the interest is the debt times
the rate of that period, and the rest of the payment lowers the debt. The last
payment is only what is left. Then for each year:

```
rent           = living area x rent per m² x 12, changed each year
upkeep         = purchase price x upkeep, changed each year
depreciation   = (building value + purchase costs x building value / purchase price) x rate,
                 until nothing is left of that amount
taxable result = rent - upkeep - interest - depreciation
tax            = taxable result x marginal tax rate
cash flow      = rent - upkeep - loan payment - tax
```

A taxable result below zero gives a tax below zero: money back, because the
loss lowers the tax on other income. With "A loss lowers other taxes" set to
**No**, the tax of such a year is zero instead.

At the end of the fixed interest period:

```
sale price    = purchase price x (1 + change of the value) ^ years
tax on sale   = (sale price - (total cost - depreciation so far)) x marginal tax rate,
                only if the sale is no more than ten years after the purchase and the result is above zero
paid out      = sale price - remaining debt - tax on sale
gain          = paid out + cash flow of all years - equity
```

The return on equity per year is the internal rate of return: the rate at which
the equity paid at the start, the cash flow at the end of each year and what is
paid out at the end are together worth nothing.

```
gross rental yield = rent of the first year / purchase price
net rental yield   = (rent - upkeep of the first year) / total cost
```

With the example:

```
purchase price   = 100,000 + 300,000                   = 400,000.00
purchase costs   = 400,000 x 10 %                      =  40,000.00
loan             = 440,000 - 100,000                   = 340,000.00
payment per year = 340,000 x 5.5 %                     =  18,700.00   (1,558.33 per month)

first year:
rent             = 100 x 12 x 12                       =  14,400.00
upkeep           = 400,000 x 1 %                       =   4,000.00
interest                                               =  11,789.85   (repayment 6,910.15)
depreciation     = (300,000 + 40,000 x 0.75) x 2 %     =   6,600.00
taxable result   = 14,400 - 4,000 - 11,789.85 - 6,600  =  -7,989.85
tax              = -7,989.85 x 42 %                    =  -3,355.74
cash flow        = 14,400 - 4,000 - 18,700 + 3,355.74  =  -4,944.26   (-412.02 per month)

after 15 years:
sale price       = 400,000 x 1.01 ^ 15                 = 464,387.58
remaining debt                                         = 206,104.58
paid out         = 464,387.58 - 206,104.58             = 258,283.00
cash flow of all years                                 = -80,249.60
gain             = 258,283.00 - 80,249.60 - 100,000    =  78,033.40
return on equity per year                              =       3.12 %
gross rental yield = 14,400 / 400,000                  =       3.60 %
net rental yield   = 10,400 / 440,000                  =       2.36 %
```

## What is not covered

- The taxes are a simple picture of those of Germany: a straight depreciation
  of the building, one marginal tax rate for every year, and a sale that is
  taxed up to and including ten years after the purchase; a sale one day later
  would be free of the tax. The exemption limit for such a sale, a tax rate that
  changes with the income, and the rules of other countries are not part of it.
- A vacant property, rent that is not paid, the costs of selling, a fee of the
  bank, and repayments beside the payment.
- One loan with one rate. The property is sold at the end of the fixed interest
  period; nothing is calculated beyond it.
- The property is bought at the start of a year. The cash flow of a year counts
  at its end for the return, also with monthly payments.
- Equity above the total cost is not counted: the notice on the page says so.
- The page was looked at in PP in the light and in the dark theme, on Linux only.

## Where it is in the code

In `plugins/python/rental_property/`:

| File | What it does |
|---|---|
| `calculating/purchase.py` | What is entered, and the example the page starts with. |
| `calculating/plan.js` | All of the arithmetic: the loan, the years, the sale, the return, the figures of the charts. Runs in the page. |
| `rendering/page.py` | The page as a whole: the entries, the notices and the results. |
| `rendering/entries.py` | The fields, their sections and what may stand in them. |
| `rendering/results.py` | The tiles, the tabs, the charts without figures and the empty table. |
| `rendering/cells.py` | The cells, how each figure is written, and the data handed to the script. |
| `rendering/cells.js` | Reads the fields, has `plan.js` calculate, writes the cells, the table and the charts. |
| `rendering/page.css` | The two columns of the page. |
| `rendering/labels.py` | Every text of the page. |

Writing and reading figures in the language of PP and keeping what is entered
is done by `plugins/shared/web/pp-fields.js`, shared with other plugins.

The tests compare the calculation with the example above, with the formula for
the remaining debt of a loan and with payments whose return is known, and they
run the script of the page with a small stand-in for the page
(`tests/page.js`). They need `node` or `gjs` and are skipped without them.
