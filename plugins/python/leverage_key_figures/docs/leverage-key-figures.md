# The plugin `leverage_key_figures`

The plugin shows the key figures of an account with securities bought on
credit: what the account is worth, how much of it is bound as margin, how
much is left before positions are sold, and how far prices may fall until
then. It uses nothing of the file open in Portfolio Performance (PP); the
account is entered in its page. It is not advice of any kind. Names and rules
differ between brokers, and the figures of the broker are the ones that count.

## The key figures

These figures say whether a position can be opened and whether positions are
sold. They are those of an account that holds shares and funds and no options
or futures:

| Key figure | Calculation | What it is |
|---|---|---|
| Gross Position Value | securities | the value of all positions |
| Net Liquidation Value | securities - loan | what the account is worth |
| Equity with Loan Value | the same | the equity that counts for the margin |
| Initial Margin | securities x initial rate | the equity needed to open the positions |
| Maintenance Margin | securities x maintenance rate | the equity needed to keep them |
| Available Funds | Equity with Loan Value - Initial Margin | at zero, no new position can be opened |
| Excess Liquidity | Equity with Loan Value - Maintenance Margin | at zero, positions are sold |
| Cushion | Excess Liquidity / Net Liquidation Value | the part of the account that is left until then |
| Leverage | Gross Position Value / Net Liquidation Value | 1 without a loan |
| Buying Power | Available Funds / initial rate | what can still be bought |

The plugin assumes that positions are sold as soon as the Excess Liquidity is
used up. This is the margin call, but one without time to pay in money. The
page warns before, when the Cushion is below 10 %. The two rates are set by
the broker for each security and change with the security and the market; in
the USA 25 % is the lowest to keep shares, and 50 % is needed to open a
position (Regulation T). Some brokers show the Buying Power as four times the
Available Funds, which is the same at an initial rate of 25 %.

The plugin adds one figure of its own, how far all prices may fall until the
Excess Liquidity is zero:

```
prices may fall by = 1 - loan / (securities x (1 - maintenance rate))
```

A fall of prices takes from the equity alone, as the loan stays. At that
fall the leverage is 1 / maintenance rate: 4 at a rate of 25 %.

The same with the initial rate is the fall from which no new position can be
opened, because the Available Funds are used up. The leverage there is
1 / initial rate: 2 at a rate of 50 %. The charts mark both points.

The page starts with an example:

| Field | Example | Meaning |
|---|---|---|
| Securities | 100,000 | what all positions are worth together, at today's prices |
| Loan | 40,000 | cash that is owed: the negative cash balance, without its sign |
| Initial margin in % | 50 | of the value of the securities |
| Maintenance margin in % | 25 | the same |
| Currency | EUR | of the two amounts; shown behind every amount |
| Fall of prices in % | 20 | the table also shows every figure after this fall |

With the example:

```
Net Liquidation Value = 100,000 - 40,000      = 60,000
Initial Margin        = 100,000 x 50 %        = 50,000
Maintenance Margin    = 100,000 x 25 %        = 25,000
Available Funds       = 60,000 - 50,000       = 10,000
Excess Liquidity      = 60,000 - 25,000       = 35,000
Cushion               = 35,000 / 60,000       = 58.33 %
Leverage              = 100,000 / 60,000      = 1.67
Buying Power          = 10,000 / 50 %         = 20,000
prices may fall by    = 1 - 40,000 / 75,000   = 46.67 %
no new position from  = 1 - 40,000 / 50,000   = 20.00 %
```

After a fall of 20 % the securities are worth 80,000: the Net Liquidation
Value is 40,000, the Available Funds are 0, the Excess Liquidity is 20,000,
the leverage 2, and prices may fall by another 33.33 %.

## The page

- **Account**: the six fields above. Every figure of the page follows them
  at once, while typing. Figures are entered the way PP writes them in its
  language.
- **Key figures**: the Net Liquidation Value, the leverage, the Excess
  Liquidity, the Cushion, the Available Funds and how far prices may fall.
  Above them the page says in which state the account is, if it is not
  fine: positions are sold (Excess Liquidity at zero or below), little is left
  until then (Cushion below 10 %), or no position can be opened (Available
  Funds at zero or below). Only the first that applies is shown.
- **What the value of the securities is made of**: two bars, each the value
  of the securities in three parts: the loan, the equity bound as margin and
  the equity that is free. The left bar counts with the Maintenance Margin,
  so its free part is the Excess Liquidity; the right one with the Initial
  Margin, so its free part is the Available Funds.
- **All figures, now and after the fall of prices**: every key figure for
  the account as entered and after the fall entered, with what it is.
- **What is left when prices fall**: the Excess Liquidity and the Available
  Funds for every fall of prices, one point every percent.
- **Leverage when prices fall**: the leverage for every fall, and a level
  line at the leverage at which positions are sold.

In both line charts an arrow with the fall of prices points at the two
points that matter: from where no new position can be opened, and where the
margin call comes and positions are sold. A point that is reached already is
marked at the left end, with "already now". Without a loan there is neither.
In the chart of the leverage the arrows are missing if the account is worth
nothing, or its leverage is beyond what is drawn.

The two line charts end ten to twenty percent behind the later of these two
points, and behind the fall entered, at 30 % at least and at 100 % at most;
without a loan they go to 100 %. The leverage is drawn up
to twice the leverage at which positions are sold: beyond, it grows without
end as the equity is used up.

If the figures are no account, the page says so and shows no figures: a
field other than the currency is empty or cannot be read, the securities are
worth nothing, a rate is not above 0 % and at most 100 %, or the fall is not
below 100 %.

What is entered is kept, see
[Keeping what is entered](../../../../docs/api/plugin.md#keeping-what-is-entered). It is
one account, whatever file is open in PP. **Reset state** brings the example
back.

## What is not covered

- One rate for all securities. A broker has a rate for each security, possibly
  a higher one for a position that is a large part of the account, and can
  change the rates at any time. The rates to enter are those of the whole
  account: its margin divided by the value of its positions.
- Shares and funds only. Options and futures have margin rules of their
  own, and so has a box spread that was sold: its value can be entered as
  part of the loan, its margin cannot be entered.
- The Special Memorandum Account (SMA) of Regulation T and the Buying Power
  within a day are not calculated.
- All prices fall alike. A fall of one security only is not shown.
- The currency is a text that is shown behind the amounts. Nothing is
  converted, and a loan in another currency than the securities is not
  covered.
- Interest on the loan, and what happens after positions were sold.
- The table cannot be sorted: its order is part of what it says.
- The page warns at a Cushion of 10 %. The level cannot be changed, and a
  broker can warn at another one or not at all.
- The definitions were taken from what a search showed of public pages, and
  were not compared with an account.

## Where it is in the code

In `plugins/python/leverage_key_figures/`:

| File | What it does |
|---|---|
| `calculating/account.py` | What is entered about the account, and the example the page starts with. |
| `calculating/margin.js` | All of the arithmetic: the key figures, the state of the account, the account after a fall of prices, the two points the charts mark, the figures of the charts. Runs in the page. |
| `rendering/page.py` | The page as a whole: the account, its key figures, and three charts. |
| `rendering/account.py` | The fields. |
| `rendering/figures.py` | The notices, the tiles and the table, with empty cells. |
| `rendering/charts.py` | The three charts, without figures. |
| `rendering/figure_cells.py` | The cells, and the data handed to the script. |
| `rendering/figure_cells.js` | Reads the fields, has `margin.js` calculate, writes the cells and the charts. |
| `rendering/figure_cells.css` | The look of the table of all figures. |
| `rendering/labels.py` | Every text of the page. |

Writing and reading figures in the language of PP and keeping what is
entered is done by `plugins/shared/web/pp-fields.js`, shared with other
plugins.

The Python part has unit tests, and so has `margin.js`, with the example above;
its tests need `node` or `gjs` and are skipped without them. `figure_cells.js`
has none.
