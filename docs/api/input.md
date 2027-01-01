# What a plugin gets

What Portfolio Performance (PP) hands to a plugin: one JSON document for its
script, and a few values for its page. What the plugin gives back is
described in [plugin.md](plugin.md), the overview of both is in
[README.md](README.md).

## The document

The script gets one JSON document with everything in it; there are no further
files and no command line arguments.

| Language | Where the document is |
|---|---|
| Python | on stdin, as text: `json.load(sys.stdin)` |
| JavaScript | in the global object `ppInput`, already parsed |

[input.example.json](input.example.json) is a complete document for a small
made-up file. PP writes it without spaces and line breaks, and `performance`
has a value for every day, where the example has only the first and the last.
[input.schema.json](input.schema.json) names every field with its type, in the
form of [JSON Schema](https://json-schema.org) (draft-07). A field that is not
listed there under `required` can be missing.

To look at the document of your own file, open the plugin `show_input` in PP. The
plugin `save_input` writes it to a file, if you
[allow it](../writing-a-plugin.md#running-a-plugin-without-pp). For the Kommer
sample file that ships with PP the document is about 1.3 MB and takes PP well under a second to build.

## The version of the input

`apiVersion` is `0.1.0`; the tab **Build** of the page behind **Plugins** names
it. A plugin says in its `plugin.json` for which version it was written:

```json
"input_version": "0.1.0"
```

PP compares the two before it shows the plugin. A plugin that does not fit is
left out, and the page behind **Plugins** says why. Which versions fit, and
which number goes up after which change, is the same as for
[the shared files](../writing-a-plugin.md#the-version-of-the-shared-files): a
field that is added raises the second number, and plugins keep working. Only
if a field is changed or removed, the first number goes up, and plugins must be
adapted.

## Sections

| Key | Content |
|---|---|
| `apiVersion`, `generatedAt` | Format version and the time of the run. |
| `app` | `name`, `version` of PP, `plugin` (the name of the plugin, which is that of its folder), `script` (the path of its entry script on the computer; the script runs as a [copy](plugin.md#files-of-a-python-plugin) in another place). |
| `gui` | `locale`, `format` (how PP's language writes numbers and dates, see below), `theme` (`light` or `dark`), `colors` (the theme's colors as `#rrggbb`), `font` (`family`, `sizePt`), `today`, `reportingPeriod` (the one selected in PP: `code`, `label`, `start`, `end`), `reportingPeriods` (all configured ones). |
| `file` | `label`, `path`, `baseCurrency`, `version`. |
| `pluginState` | For a stateful plugin: what its page kept with `ppSaveState`, any JSON value. What is `null` in an object is left out, with its key. Missing if nothing was kept yet. See [plugin.md](plugin.md#keeping-what-is-entered). |
| `securities` | Master data, attributes, properties, events, `latest` price (without `date` if PP does not know it) and all historical `prices` as `[date, value]` pairs. |
| `accounts`, `portfolios` | Master data, attributes and their own `transactions`, exactly as booked. |
| `transactions` | All transactions as one list with one entry per event, see below. |
| `watchlists`, `investmentPlans`, `taxonomies`, `dashboards` | As stored in the file. Taxonomies contain the full classification tree with assignments and weights. |
| `settings` | `bookmarks`, `attributeTypes`, `configurationSets` (saved view settings). |
| `atOpening` | The transactions as they were when the file was opened, see [below](#atopening). |
| `exchangeRates` | For each foreign currency in use: `base` (the base currency of the file), `term` (the foreign currency) and all `rates` as `[date, value]` pairs. One unit of `base` costs `value` units of `term`. A currency without an exchange rate in PP is missing. |
| `statementOfAssets` | Calculated for today: `date`, `currency`, `totalAssets`, the `positions` of the whole file, the value of each account in `accounts`, and in `portfolios` each securities account with its value and its own `positions`: `security`, `name`, `shares`, `price` and `localValue`. |
| `performance` | Calculated for the selected reporting period, see below. |
| `errors` | Sections PP could not build, each with `section` and `message`. Normally empty. |
| `timingsMillis` | Time PP needed per section. |

A section that fails does not stop the run: its key is missing and the reason is
in `errors`. A script that needs a section has to check for it, or it shows too
little and nobody notices. The shared parsing does that for the sections it
reads (`read_document` in Python, `ppParse.transactions` in JavaScript): it
stops, and PP shows which section is missing and why.

### Sections on request

The sections from `securities` to `performance` can be large, and the
calculated ones take time. A plugin can name the ones it needs in its
`plugin.json` (`"required_data": ["securities", "transactions"]`); PP then
builds only those, and the others are missing. With `"all"`, a plugin
gets all of them. `apiVersion`, `generatedAt`, `app`, `gui`, `file`, `errors`
and `timingsMillis` are part of every document, and so is `pluginState` once
something was kept.

## Conventions

- Objects refer to each other by `uuid`.
- Dates are `YYYY-MM-DD`, date-times `YYYY-MM-DDTHH:MM:SS`. `updatedAt` is a
  moment in UTC and ends with `Z`.
- Amounts, shares and prices are plain decimal numbers, not PP's internal
  integers. Rates of return are fractions: `0.134` means 13.4 %.
- Money in a foreign currency is an object `{ "amount": ..., "currency": ... }`.
- A value PP does not have or cannot calculate is left out: its key is
  missing. A key never has the value `null`, so read optional values with a
  default (`record.get("note")` in Python, `record.note || ''` in JavaScript).

## `gui.format`

How the language of PP writes numbers and dates, so that a page can look like
PP without knowing the rules of every language.

| Field | Content | German | American English |
|---|---|---|---|
| `decimalSeparator` | between the whole part and the decimals | `,` | `.` |
| `groupingSeparator` | between groups of three digits | `.` | `,` |
| `datePattern` | the short date with all digits written out: `dd`, `MM` and `yyyy` in the order and with the separators of the language | `dd.MM.yyyy` | `MM/dd/yyyy` |

`datePattern` is `yyyy-MM-dd` for a language whose short date is not made of
digits only. The formatter of the Python library uses these three values. A
JavaScript plugin can pass `gui.locale` to `Intl` instead.

## Transactions

A purchase is stored twice in PP, once in the securities account and once in
the cash account, and a transfer once on each side.

`transactions` holds each event once, oldest first. It is the list to count
and to add up. Which of the two records stands for the event follows PP's own
list of all transactions: the record of the securities account for a purchase
or sale, the record of the sending side for a transfer.

| Field | Content |
|---|---|
| `uuid` | of the record that stands for the event |
| `type` | `PURCHASE`, `SALE`, `INBOUND_DELIVERY`, `OUTBOUND_DELIVERY`, `SECURITY_TRANSFER`, `CASH_TRANSFER`, `DEPOSIT`, `REMOVAL`, `DIVIDEND`, `INTEREST`, `INTEREST_CHARGE`, `TAX`, `TAX_REFUND`, `FEE`, `FEE_REFUND` |
| `dateTime` | most transactions have no time of day and are at `00:00:00` |
| `currency`, `amount` | the booked total; for a purchase it includes fees and taxes |
| `shares`, `security` | if the transaction has them; `security` is a `uuid` |
| `account`, `portfolio` | the `uuid` of the cash account and of the securities account in which it took place; a purchase or sale has both |
| `targetAccount`, `targetPortfolio` | where a transfer went to |
| `targetAmount` | what arrived, with `amount` and `currency`, if a cash transfer arrived with another amount or in another currency |
| `exDate` | of a dividend, a date |
| `units` | the parts of the amount: `type` (`FEE`, `TAX` or `GROSS_VALUE`) and `amount`; `forex` and `exchangeRate` if the part was originally in another currency |
| `note`, `source`, `updatedAt` | as stored |

The names of `type` are those of PP's JSON export. They are the same in every
language of PP.

In a damaged file a transaction can name a security or an account that the
file no longer has. Its `uuid` is handed over as it is. The Python library
leaves such a part empty and names it in `dangling` of the transaction.

`accounts[].transactions` and `portfolios[].transactions` hold the records
exactly as stored: both sides of a purchase or transfer, each with a
`crossEntry` that points to the other, and with the type names PP uses
internally (`BUY`, `DIVIDENDS`, `DELIVERY_INBOUND`, ...). They are needed only
to look at one side on its own.

For the sample file that is 111 stored records and 102 transactions.

## `atOpening`

When a file is opened, PP keeps a copy of its transactions in memory, so that
a plugin can say what has changed since then. Saving the file does not
change the copy; closing and opening the file makes a new one.

| Field | Content |
|---|---|
| `openedAt` | when the file was opened, a date-time |
| `transactions` | the transactions of that moment, in the form of [`transactions`](#transactions) |
| `securities`, `accounts`, `portfolios` | what the transactions refer to, with nothing but `uuid`, `name` and `currency` as they were then; a securities account has no `currency` |

A transaction, a security and an account keep their `uuid` for good, so the
two lists can be compared by it.

## `performance`

- `start`, `end`, `currency`, `costMethod` (`FIFO`),
- `ttwror`, `ttwrorAnnualized`, `irr`, `volatility`, `semiVolatility`,
  `maxDrawdown`, `maxDrawdownDurationDays`,
- `breakdown`: `openingValue`, `capitalGains`, `realizedCapitalGains`,
  `earnings`, `fees`, `taxes`, `currencyGains`, `transfers`, `closingValue`,
  `absoluteDelta`,
- `series`: one value per day in `dates`, `totals`, `transferals`,
  `accumulatedReturn`, `dailyReturn`,
- `securities`: per security the shares held, market value, cost, gains,
  dividends, fees, taxes, `irr` and `ttwror`,
- `warnings`: messages from PP's calculation.

## In the page

PP adds this to the head of every page, before anything of the plugin, whatever
language the plugin is written in:

| In the page | Content |
|---|---|
| `window.ppState` | what the page kept the last time with `ppSaveState`, `null` if nothing yet; only for a stateful plugin. See [plugin.md](plugin.md#keeping-what-is-entered). |
| `window.ppView` | how the page looked the last time, as it was kept with `ppSaveView`; `null` if nothing yet. See [plugin.md](plugin.md#keeping-how-a-page-looks). |
| CSS variables `--pp-...` | the colors and the font of PP, see below |

Outside of PP, for example in a normal browser, all of them are missing.

### Colors and font

A page that sets no colors and no font of its own looks like PP, in the light
and in the dark theme, without doing anything. For its own styles it has these
CSS variables:

| Variable | Meaning |
|---|---|
| `--pp-background`, `--pp-foreground` | background and text of PP |
| `--pp-gray-foreground` | secondary text |
| `--pp-hyperlink` | links |
| `--pp-chip-background` | small labels |
| `--pp-warning-foreground`, `--pp-warning-background` | warnings |
| `--pp-red-foreground`, `--pp-red-background`, `--pp-green-foreground`, `--pp-green-background` | red and green of the theme |
| `--pp-positive-foreground`, `--pp-negative-foreground` | the colors the user chose for gains and losses |
| `--pp-font-family`, `--pp-font-size` | font of the user interface |

The script finds the same colors in `gui.colors` of the document, without `--pp-`
and in camel case: `grayForeground`.
