# The plugin `private_property`

The plugin says how expensive a property to live in should be at most, for an
income, its costs and the equity, if it is to be free of debt after a number of
years. Three rules of thumb each give a highest price, and the lowest of them
counts. It also shows the loan for this price year by year. It uses nothing of the file open in Portfolio Performance (PP) but its
currency; everything is entered in its page.
The figures are estimates and not advice of any kind: a bank decides by rules
of its own.

## The page

The entries are on the left, in three sections, and the results on the right.
Every figure, chart and table follows while something is typed. What is entered
is kept, and **Reset state** puts the example back. The example is made up:

| Entry | Example | Meaning |
|---|---|---|
| Net income | 5,000 | per month, of everyone who pays for the property |
| Living costs | 2,800 | per month, everything but housing |
| Running costs of the property | 500 | per month: heating, water, charges, repairs |
| Equity | 100,000 | what is not borrowed |
| Real estate transfer tax, notary and land register, agent's fee | 5 %, 2 %, 3 % | the purchase costs, in percent of the purchase price |
| Free of debt after | 30 years | when the last payment is made. The loan is as large as the payments of these years pay back. |
| Borrowing rate | 3.5 % | the interest of the loan per year |
| Fixed interest period | 15 years | how long the borrowing rate holds |
| Borrowing rate afterwards | 5 % | for the rest of the years, with the same payment |

Above the results the page says which rule sets the limit. The results have five
tiles (highest purchase price, loan, payment per month, its share of the net
income, free of debt after) and five tabs: **Summary**, which starts with the
highest price by each of the three rules and then has every key figure,
**Purchase** (where the money comes from and what it pays for), **Monthly
Payments** (how much of the payment is repayment and how much is interest, for
each year of the loan), **Loan** (remaining debt and interest paid over the
years) and **Year by Year** with a table of all years of the loan.

## The calculation

| Rule of thumb | The highest price by it |
|---|---|
| **Your budget**: the payment is at most what is left after the living costs and the running costs | the price that this payment allows |
| **Your income**: the payment is at most 35 percent of the net income | the price that this payment allows |
| **Your equity**: it pays at least the purchase costs | equity / purchase costs in percent |

The lowest of the three is the highest purchase price.

The loan that a payment allows is the one that the same payment every month just
pays back in the years entered: at the borrowing rate during the fixed interest
period, and at the other rate after it. With r as a twelfth of a rate and n as the
number of its months:

```
worth of n payments    = (1 - (1 + r)^-n) / r                 n if r is zero
loan for a payment     = payment x (worth at the first rate
                         + worth at the rate afterwards / (1 + first r)^(months at the first rate))
price for a payment    = (loan + equity) / (1 + purchase costs in percent)
purchase costs         = highest purchase price x purchase costs in percent
```

The fewer years, the smaller the loan. A higher rate afterwards makes it smaller
too, and plays no part if the loan is paid back within the fixed interest period.
Where the equity sets the limit, it pays just the purchase costs and the loan
pays all of the price; the payment is then lower than the other two rules allow.

Each month the interest is the debt times a twelfth of the borrowing rate, and
the rest of the payment lowers the debt. After the fixed interest period the
other rate counts, with the same payment, until the loan is paid back.

The page says if nothing is left for a loan. If there are purchase costs but no
equity, it shows no price, as nothing pays them.

With the example:

```
1. budget: payment     = 5,000 - 2,800 - 500                =   1,700.00
           loan        = 1,700 x (139.88 + 126.46 / 1.6892) = 365,067.49
           price       = (365,067.49 + 100,000) / 1.10      = 422,788.62
2. income: payment     = 5,000 x 35 %                       =   1,750.00
           price       = (375,804.77 + 100,000) / 1.10      = 432,549.79
3. equity: price       = 100,000 / 10 %                     = 1,000,000.00
highest purchase price = the lowest of the three            = 422,788.62
purchase costs         = 422,788.62 x 10 %                  =  42,278.86
first payment          = 365,067.49 x 3.5 % / 12 interest   =   1,064.78   (repayment 635.22, 2.09 % per year)
remaining debt after 15 years                               = 214,973.91
interest in these 15 years                                  = 155,906.43
interest in all 30 years                                    = 246,932.51
all payments           = 1,700 x 12 x 30                    = 612,000.00   (loan + interest)
```

## What is not covered

- How a bank decides: its own figures for living costs, the age of the
  borrowers, other loans, and what it lends at most against the value of the
  property.
- The 35 percent are a rule of thumb. They cannot be changed in the page.
- Subsidies, repayments beside the payment, a payment that changes, and the
  costs of moving in or of renovating.
- The income and the costs stay the same for all years.
- The loan lasts 60 years at most, and is paid back with whole years of payments.
- The page was looked at in PP in the light and in the dark theme, on Linux only.

## Where it is in the code

In `plugins/python/private_property/`:

| File | What it does |
|---|---|
| `calculating/household.py` | What is entered, and the example the page starts with. |
| `calculating/budget.js` | All of the arithmetic: the rules and their limits, the loan for a payment, the price, the loan year by year, the figures of the charts. Runs in the page. |
| `rendering/page.py` | The page as a whole: the entries, the notices and the results. |
| `rendering/entries.py` | The fields, their sections and what may stand in them. |
| `rendering/results.py` | The tiles, the tabs, the charts without figures and the empty table. |
| `rendering/cells.py` | The cells, how each figure is written, and the data handed to the script. |
| `rendering/cells.js` | Reads the fields, has `budget.js` calculate, writes the cells, the table and the charts. |
| `rendering/page.css` | The two columns of the page. |
| `rendering/labels.py` | Every text of the page. |

Writing and reading figures in the language of PP and keeping what is entered
is done by `plugins/shared/web/pp-fields.js`, shared with other plugins.

The tests compare the calculation with the example above and with a loan that
is followed payment by payment, and they run the script of the
page with a small stand-in for the page (`tests/page.js`). They need `node` or
`gjs` and are skipped without them.
