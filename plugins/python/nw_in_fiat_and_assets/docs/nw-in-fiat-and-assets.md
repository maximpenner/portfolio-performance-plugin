# The net worth in currency and in an asset: the plugin `nw_in_fiat_and_assets`

The plugin draws the net worth of the file on every day from the first to the
last transaction, twice in one chart: in the currency of the file on the left
axis, and in units of an asset on the right one. The asset is any security of
the file that has prices, held or not: a fund, a share, or gold if the file has
a security for it.

## What is calculated

**The net worth** of a day is what all cash accounts and all securities accounts
hold at the end of it. It follows the rules of the statement of assets of
Portfolio Performance (PP):

- A security counts with its price of the day or, if it has none, with the last
  one before. Before its first price that one counts. The price PP fetched last
  counts from its day on.
- A security without any price counts with what was paid or received for a share
  in its last transaction, without fees and taxes.
- Another currency is converted with the exchange rate of the day or the last
  one before. Before the first rate that one counts.

**The net worth in the asset** is the net worth of a day divided by the price of
the asset on that day, in the currency of the file: how many units the whole net
worth would have bought. A unit is what the prices are for: a share of a fund
or, for gold, the ounce or the gram they are quoted for.

The line of the asset is drawn only from its first to its last price, as far
as that is within the chart. Within this time, a day without a price has the
last one before.

### Example

| Day | Booked | Cash | Fund | Net worth | One ounce of gold | Net worth in gold |
|---|---|---|---|---|---|---|
| 1 January | deposit of 1,000 EUR | 1,000 EUR | | 1,000 EUR | no price | |
| 2 January | 10 shares of a fund at 50 EUR, fee 5 EUR | 495 EUR | 500 EUR | 995 EUR | 2,000 USD | 0.62188 |
| 3 January | deposit of 5 EUR, the fund is at 52 EUR | 500 EUR | 520 EUR | 1,020 EUR | 2,040 USD | 0.62500 |

One euro costs 1.25 USD on these days, so an ounce costs 1,600 EUR on the 2nd and
1,632 EUR on the 3rd: 995 / 1,600 = 0.62188 and 1,020 / 1,632 = 0.625. On the
1st gold has no price, so its line starts on the 2nd.

## The page

- **Asset**: the securities that have a price on at least one day of the chart, in
  the order of their names. The remark behind the list says from when to when
  the chosen one has prices.
- **Start both y-axis at 0**: a checkbox that makes the left and the right axis
  start exactly at 0, so that the height of a line shows how large the net worth
  is. Only if the net worth was negative on a day, the axes reach further down,
  because the line would be cut off otherwise.
- **The chart**: one point per day. Without the checkbox, the left axis starts
  and ends at round figures; the right one reaches from the lowest to the
  highest value of its line, with some room below and above. Hovering shows
  both figures of a day, and **Show as table** lists those of all days that are
  shown. Dragging with the left mouse button zooms in to some of the days,
  which stay when another asset is chosen, dragging with the middle one moves
  on to other days, and a right click shows all again. A click on a name above
  the chart hides its line.
- **Securities that cannot be chosen**, below the chart: those without a price in
  this time, and those in a currency without an exchange rate.

What has no exchange rate at all is not counted, and the page names it. If the
first transaction is more than 100 years before the last one, usually because
of a mistyped year, the chart shows the last 100 years only and says so.

The asset and the checkbox are kept for each file, see
[Keeping what is entered](../../../../docs/api/plugin.md#keeping-what-is-entered):

```json
{
  "/home/me/portfolio.xml": { "asset": "<uuid of the security>", "startAtZero": true }
}
```

## What is not covered

- The two lines have axes of their own. That they cross, or which of them is
  above the other, means nothing.
- The conversion is a calculation only: it knows neither the costs of buying the
  asset nor its dividends.
- Within the time of its prices, an asset has a line even if it has no price for
  months: the last one before counts, as in PP.
- A currency cannot be chosen as the asset, except if the file has a security with
  its exchange rate as price.
- PP counts a currency without an exchange rate one to one. The plugin leaves it
  out instead.
- PP rounds the value of each position to a cent, the plugin only the sum. The two
  can differ by some cents.
- Deposits are part of the net worth: a rising line is not the same as a gain.

The net worth was compared with what PP itself calculates: for the files of
`testfiles_pp/` except `sales.xml` over one year and for today, and for each day of a larger file made
for it, with transactions of every type except a transfer of shares and in three
currencies. The largest difference was 0.03 EUR.

## Where it is in the code

`plugins/python/nw_in_fiat_and_assets/`:

| File | Content |
|---|---|
| `calculating/assets.py` | What one unit of each asset costs on each day. |
| `calculating/conversion.js` | Divides the net worth by the price of the asset. Runs in the page, because the asset is chosen there. |
| `rendering/page.py` | The page as a whole. |
| `rendering/asset_choice.py` | The list of the assets with the data the page gets for them, and the checkbox. |
| `rendering/net_worth_chart.py` | The chart, with an empty line for the asset. |
| `rendering/page.js` | Reads what is chosen, has the net worth converted and hands it to the chart; has the choice kept by `plugins/shared/web/pp-fields.js`. |
| `rendering/page.css` | The width of the list and the place of the checkbox. |
| `rendering/labels.py` | Every text of the page. |

The net worth is calculated by `plugins/shared/python/calculate/`, which
`progression` uses as well:

| File | Content |
|---|---|
| `days.py` | The days from the first to the last transaction; which value holds on each of them. |
| `net_worth.py` | The net worth of each day: cash, and shares at their price. |
| `prices.py` | The prices of a security, with the one fetched last. |
| `daily_rates.py` | The exchange rate of each day, with `Currencies` of the same folder. |

Both stages in Python have unit tests, and so has `conversion.js`; its tests
need `node` or `gjs` and are skipped without them. `page.js` has none.
