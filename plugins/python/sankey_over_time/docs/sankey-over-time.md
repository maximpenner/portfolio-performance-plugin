# The plugin `sankey_over_time`

Shows in a Sankey diagram which securities were in which securities account at the
end of each year, and what happened to their shares in between: which stayed, which
were moved to another account, which were bought and which were sold.

## The diagram

- **Columns**: the last day of each year, from the year of the first transaction with
  shares on, and today as the last one. Above each are the day and what all blocks
  of the column add up to.
- **Blocks**: one security in one securities account, as tall as its value on that day.
  The blocks of an account stand together below its name. The accounts are in the order
  of their names, and in each the security comes first that was worth most at the end
  of any of the years. **Minimize turns** puts them in another order.
- **Bands**: where the shares of a block went until the next column. A band between two
  blocks stands for shares that stayed, or that were moved to another securities
  account. Its left end is as wide as the shares were worth on the first day, and its right
  end as they were worth on the second one: it gets wider or narrower as the price
  and the exchange rate change.
- A band that **fades in** stands for all shares that came since the last column and
  are still there, bought or delivered. One that **fades out** stands for all shares
  that were there and have left, sold or delivered to somewhere else. Each is one band
  per year and block, however many transactions there were.

Hovering over a block or a band shows its figures, and brings out the same security in all
columns and accounts. **Show as table** shows the values of the blocks as a table.

| Choice | Meaning |
|---|---|
| **Blocks show** | **Value on the day**, or **Amount paid**: what was paid for the shares that are there. A band is then as wide at one end as at the other. |
| **Colors by** | **Security** or **Securities account**. The first eight have a color of their own, all others are gray. |
| **Combine below** | A security that was below this part of everything at the end of every year is combined with the others like it, in each securities account as **Other**. 2 % at first. If there is only one such security, it is shown as it is. |
| **Keep space of accounts** | Each account has a strip of its own across all years, as tall as it is in the year where it needs most. What it does not need of it stays empty. Not checked at first: the other accounts then move into the space that is free. |
| **Lines between accounts** | A line between each two accounts. It is straight if the space of the accounts is kept, and otherwise bends where an account needs the room. Only what is moved to another account crosses it. |
| **Minimize turns** | The accounts, and the securities in each, are in the order in which the bands go up and down least: as few of them as possible, and not far. The order is the same in all years. |

What was both bought and sold between two columns is in none of them. It is listed
in the table below the diagram.

## How it is calculated

- **Which shares leave**: those that came first, in each securities account on its
  own (first in, first out). Shares that are moved to another account keep the day they
  came and what was paid for them. Within a day shares come before they leave.
- **Value**: shares times the price of the day, or of the last day before that has one.
  Before the first price that one is used. A security without any price is worth what
  was paid or received for a share the last time. These are the rules of Portfolio
  Performance.
- **Amount paid**: the amounts of the purchases and deliveries, with fees and taxes.
- **Amount received**: the amounts of the sales and deliveries, after fees and taxes. If
  one sale takes shares of several bands, each gets its part by the number of shares.
- **Currencies**: everything is in the currency of the file. Values use the
  exchange rate of their day, and amounts the one of the day of the transaction.

## An example

Opened on 2024-06-30, with two securities accounts:

| Day | Transaction | Shares | Amount |
|---|---|---|---|
| 2022-03-01 | Purchase of Example Fund, Old Bank | 100 | 900 |
| 2022-05-02 | Purchase of Example AG, Old Bank | 10 | 180 |
| 2023-02-01 | Purchase of Example Fund, Old Bank | 20 | 220 |
| 2023-06-01 | Transfer of Example Fund, Old Bank to New Bank | 40 | 440 |
| 2023-09-01 | Sale of Example AG, Old Bank | 10 | 260 |
| 2024-02-01 | Purchase of Example AG, Old Bank | 5 | 150 |
| 2024-03-01 | Sale of Example AG, Old Bank | 5 | 170 |
| 2024-04-02 | Sale of Example Fund, Old Bank | 70 | 980 |

A share of Example Fund costs 10 at the end of 2022, 12 at the end of 2023 and 15 today;
one of Example AG 20 at the end of 2022.

| Column | Old Bank, Example Fund | Old Bank, Example AG | New Bank, Example Fund |
|---|---|---|---|
| 2022-12-31 | 100 shares: 1,000 | 10 shares: 200 | |
| 2023-12-31 | 80 shares: 960 | | 40 shares: 480 |
| Today | 10 shares: 150 | | 40 shares: 600 |

- **From 2022 to 2023** the 100 shares of the fund part: 40 are moved to New Bank, a
  band that is 400 wide at its left end and 480 at its right one. 60 stay, 600 and 720
  wide. A band fades in for the 20 that were bought: they cost 220 and are worth 240
  at the end of the year. The band of Example AG fades out.
- **From 2023 to today** 70 shares of the fund are sold in Old Bank: the 60 that are left
  of the first purchase and 10 of the second one. 60 × 9 + 10 × 11 = 650 was paid for them, and
  980 was received.
- **In no column** are the 5 shares of Example AG that were bought and sold in 2024. They
  are in the table below the diagram: 150 paid, 170 received, a difference of 20.

## What is not covered

- Only the ends of the years are shown. What was moved to another account and back within
  a year looks as if it had stayed.
- Cash accounts are not part of the diagram, and neither are dividends. The
  difference between the value and the amount paid is therefore not the whole gain.
- The change in value of a band is the one of the shares in it, with that of the
  exchange rate. It is not split into the two.
- If more shares leave a securities account than were there, the plugin says so and
  names the security. The next shares that come make up for them, as Portfolio Performance
  counts them, and what was paid for shares that were moved without being there is taken
  from the transfer.
- A security without an exchange rate into the currency of the file is left out, and named.
- A transaction dated after today is left out. Of more than 100 years only the last 100 are
  shown.
- A share split or any other event that changes the number of shares without a
  transaction is not known to the plugin.
- What is chosen above the diagram is not kept when the page is left.
- **Minimize turns** cannot try every order, there are too many: a better one than it
  finds can exist. It takes up to about a second. A wide band counts as much as a
  narrow one.
- The scripts that draw the diagram and write the details have no tests; the one that
  puts the blocks and bands together has.

## Where it is in the code

`plugins/python/sankey_over_time/`:

| File | Content |
|---|---|
| `calculating/lots.py` | The way of the shares from the end of one year to the end of the next, first in, first out. |
| `calculating/__init__.py` | The days, the prices, the order of the accounts and securities, and the figures of every block and band. The limit of 100 years is set here. |
| `calculating/diagram.js` | Runs in the page: combines the small securities, and puts the blocks and bands together for what is chosen. |
| `rendering/` | `page.py` for the page and the data for its scripts, `page.js` for the colors, the details and the choices, `labels.py` with every text. |

The diagram is the element `<pp-sankey>`, see
[plugins/shared/web/README.md](../../../shared/web/README.md#sankey-diagram). The price of
a day, the exchange rates and the order of the transactions are in
`plugins/shared/python/calculate/`, shared with other plugins.
