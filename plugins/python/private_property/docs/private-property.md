# The plugin `private_property`

The plugin calculates how expensive a property to live in may be: from the
income, the costs and the equity to the loan that can be paid and the highest
purchase price, with the loan year by year. It uses nothing of the file open in
Portfolio Performance (PP) but its currency; everything is entered in its page.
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
| Borrowing rate, initial repayment | 3.5 %, 2 % | together the payment, which stays the same |
| Fixed interest period | 15 years | how long the borrowing rate holds |
| Borrowing rate afterwards | 5 % | for the rest of the loan, with the same payment |

The results have five tiles (highest purchase price, loan, payment per month,
its share of the net income, paid back after) and six tabs: **Summary**, which
starts with the rule for the highest purchase price in three steps, each with
the figures entered, and then has every key figure, **Monthly Budget** (where the income of a month goes),
**Purchase** (where the money comes from and what it pays for), **Loan**
(remaining debt and interest paid over the years), **Borrowing Rate** (the
highest purchase price for other rates) and **Year by Year** with a table of
all years of the loan.

## The calculation

```
payment per month      = net income - living costs - running costs
loan                   = payment per month x 12 / (borrowing rate + initial repayment)
highest purchase price = (loan + equity) / (1 + purchase costs in percent)
purchase costs         = highest purchase price x purchase costs in percent
```

Each month the interest is the debt times a twelfth of the borrowing rate, and
the rest of the payment lowers the debt. After the fixed interest period the
other rate counts, with the same payment, until the loan is paid back.

The page warns if nothing is left for a loan, if the payment is more than
35 percent of the net income, if the equity does not pay the purchase costs,
and if the payment does not cover the interest after the fixed interest period.

With the example:

```
payment per month      = 5,000 - 2,800 - 500                =   1,700.00   (34 % of the net income)
loan                   = 1,700 x 12 / 5.5 %                 = 370,909.09
highest purchase price = (370,909.09 + 100,000) / 1.10      = 428,099.17
purchase costs         = 428,099.17 x 10 %                  =  42,809.92
first payment          = 370,909.09 x 3.5 % / 12 interest   =   1,081.82   (repayment 618.18)
remaining debt after 15 years                               = 224,841.36
interest in these 15 years                                  = 159,932.27
paid back after                                             = 31.1 years   (373 payments)
interest until then                                         = 262,545.17
```

## What is not covered

- How a bank decides: its own figures for living costs, the age of the
  borrowers, other loans, and what it lends at most against the value of the
  property.
- The 35 percent are a rule of thumb, not a limit of the calculation.
- Subsidies, repayments beside the payment, a payment that changes, and the
  costs of moving in or of renovating.
- The income and the costs stay the same for all years.
- The loan is followed for 60 years at most, and only one year further once the
  payment no longer covers the interest.
- The page was looked at in PP in the light and in the dark theme, on Linux only.

## Where it is in the code

In `plugins/python/private_property/`:

| File | What it does |
|---|---|
| `calculating/household.py` | What is entered, and the example the page starts with. |
| `calculating/budget.js` | All of the arithmetic: the loan for a payment, the price, the loan year by year, the figures of the charts. Runs in the page. |
| `rendering/page.py` | The page as a whole: the entries, the notices and the results. |
| `rendering/entries.py` | The fields, their sections and what may stand in them. |
| `rendering/results.py` | The tiles, the tabs, the charts without figures and the empty table. |
| `rendering/cells.py` | The cells, how each figure is written, and the data handed to the script. |
| `rendering/cells.js` | Reads the fields, has `budget.js` calculate, writes the cells, the table and the charts. |
| `rendering/page.css` | The two columns of the page. |
| `rendering/labels.py` | Every text of the page. |

Writing and reading figures in the language of PP and keeping what is entered
is done by `plugins/shared/web/pp-fields.js`, shared with other plugins.

The tests compare the calculation with the example above and with the formulas
for the remaining debt and the term of a loan, and they run the script of the
page with a small stand-in for the page (`tests/page.js`). They need `node` or
`gjs` and are skipped without them.
