# The plugin `saving_sensitivity`

The plugin says what an initial sum and regular savings grow to with compound
interest, and how much the final sum changes if one of the entries is higher or
lower. It uses nothing of the file open in Portfolio Performance (PP) but its
currency; everything is entered in its page. The figures are estimates and not
advice of any kind.

## The page

The entries are on the left, in three sections, and the results on the right.
Every figure, chart and table follows while something is typed. What is entered
is kept, and **Reset state** puts the example back. The example is made up:

| Entry | Example | Meaning |
|---|---|---|
| Initial sum | 10,000 | what is there on the first day |
| Saving rate | 500 | what is paid each time |
| Paid | monthly | how often: monthly, quarterly or yearly |
| Time of payment | in arrears | at the start (in advance) or at the end (in arrears) of each month, quarter or year |
| Yearly increase | 0 % | by how much the saving rate rises after each year |
| Interest rate per year | 5 % | the nominal rate |
| Credited | monthly | how often interest is credited: monthly, quarterly or yearly |
| Years | 20 | the duration, in whole years |

The results have five tiles (final sum, paid in, interest earned, share of
interest, effective interest per year), the tabs **Summary** and **Year by
Year**, and a group of tabs about the sensitivity of the final sum:

| Tab | What is varied |
|---|---|
| **Saving Rate** | from nothing to twice the entry; up to 1,000 if it is zero |
| **Interest Rate** | up to 5 percentage points below and above the entry, in steps of 0.5, between 0 and 100 % |
| **Initial Sum** | from nothing to twice the entry; up to 20,000 if it is zero |
| **Duration** | up to 10 years shorter and longer, but at least one year |
| **Yearly Increase** | like the interest rate |
| **Timing** | the same amount per year paid monthly, quarterly or yearly, in advance or in arrears; and interest credited monthly, quarterly or yearly. Both show the difference to the final sum of the entries. |

Only one entry is varied at a time. An arrow shows what is entered.

## The calculation

The savings are followed month by month. Each month earns a twelfth of the
yearly rate on the sum of that month, and what was earned is credited at the end
of each month, quarter or year. Until then it earns nothing itself: a payment in
the middle of an interest period earns simple interest up to its end.

```
interest each time      = interest rate per year / times per year
effective interest      = (1 + interest each time)^(times per year) - 1
saving rate of a year   = saving rate x (1 + yearly increase)^(year - 1)
```

If payments and interest have the same period, with i as the interest each time
and n as the number of periods, the result is that of the usual formula:

```
final sum = initial sum x (1 + i)^n + saving rate x ((1 + i)^n - 1) / i       in arrears
                                      saving rate x ... x (1 + i)             in advance
```

With the example:

```
interest each time      = 5 % / 12                                 =     0.417 %
(1 + i)^240                                                        =     2.712640
initial sum             = 10,000 x 2.712640                        =  27,126.40
savings                 = 500 x 1.712640 / 0.00416667              = 205,516.83
final sum                                                          = 232,643.24
paid in                 = 10,000 + 240 x 500                       = 130,000.00
interest earned                                                    = 102,643.24   (44.1 % of the final sum)
effective interest      = (1 + 5 % / 12)^12 - 1                    =     5.116 %
```

## What is not covered

- Taxes, fees and inflation.
- Prices that go up and down: the interest is the same in every year.
- Withdrawals, and payments beside the saving rate.
- The interest rate cannot be below zero, and the duration is 60 years at most.
- How far an entry is varied cannot be changed in the page.
- The page was looked at in PP in the light and in the dark theme, on Linux only.

## Where it is in the code

In `plugins/python/saving_sensitivity/`:

| File | What it does |
|---|---|
| `calculating/savings.py` | What is entered, and the example the page starts with. |
| `calculating/savings.js` | All of the arithmetic: the savings year by year, how far each entry is varied, the figures of the charts. Runs in the page. |
| `rendering/page.py` | The page as a whole: the entries, the notices and the results. |
| `rendering/entries.py` | The fields, their sections and what may stand in them. |
| `rendering/results.py` | The tiles, the tabs, the charts without figures and the empty table. |
| `rendering/cells.py` | The cells, how each figure is written, and the data handed to the script. |
| `rendering/cells.js` | Reads the fields, has `savings.js` calculate, writes the cells, the table and the charts. |
| `rendering/page.css` | The two columns of the page. |
| `rendering/labels.py` | Every text of the page. |

Writing and reading figures in the language of PP and keeping what is entered
is done by `plugins/shared/web/pp-fields.js`, shared with other plugins.

The tests compare the final sum of every combination of intervals with one that
is added up payment by payment, and they run the script of the page with a small
stand-in for the page (`tests/page.js`). They need `node` or `gjs` and are
skipped without them.
