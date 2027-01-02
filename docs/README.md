# Documentation

The [README](../README.md) of the repository gives the overview: what the
plugin system is, how Portfolio Performance (PP) is patched and built, and
which plugins exist. Everything else is in this folder, except for what
concerns a single plugin: that is in `docs/` of its folder, see
[The plugins](#the-plugins).

## Using the plugins

| To | Read |
|---|---|
| find the plugins in PP, run one, and know what happens if one fails | [using-plugins-in-pp.md](using-plugins-in-pp.md) |
| refer to a transaction from a note | [references.md](references.md) |

## Writing a plugin

| To | Read |
|---|---|
| write a plugin, step by step | [writing-a-plugin.md](writing-a-plugin.md) |
| know what a plugin gets from PP and gives back: the interface, with a whole plugin of a few lines | [api/README.md](api/README.md) |
| look up a field of the data | [api/input.md](api/input.md) |
| look up a setting, what a page can do or how to keep something | [api/plugin.md](api/plugin.md) |
| build a page from the graphical elements: tables, tabs, charts, a timeline, a Sankey diagram | [plugins/shared/web/README.md](../plugins/shared/web/README.md) |

## Working on this repository

| To | Read |
|---|---|
| patch and build PP, and understand what the scripts do to the checkout | [patching-and-building.md](patching-and-building.md) |
| check in PP that the plugins still work | [testfiles.md](testfiles.md) |
| know what does not work, what exists twice and what was not tried | [limitations.md](limitations.md) |

## The plugins

In the groups and the order in which PP lists them. A plugin with more to say
than the table has a document in its folder, or several: its rules, what is not
covered and where the code is, and for figures a worked example.

| Group | Plugin | What it is for | Described in |
|---|---|---|---|
| System | `show_input` | Shows all of the input, the data PP hands to the plugins. | [api/input.md](api/input.md) |
| System | `save_input` | Saves all of the input as a file, to run a plugin without PP. Only if its `plugin.json` allows it. | [writing-a-plugin.md](writing-a-plugin.md#running-a-plugin-without-pp), [testfiles.md](testfiles.md#checking-a-plugin-with-the-script) |
| System | `elements_gallery_python` | Shows every graphical element with the HTML that makes it. | [plugins/shared/web/README.md](../plugins/shared/web/README.md) |
| System | `elements_gallery_javascript` | The same page, built by a JavaScript plugin. | [writing-a-plugin.md](writing-a-plugin.md#javascript) |
| System | `hello_python` | A plugin as short as possible, to start a new one from. | [api/README.md](api/README.md#a-whole-plugin) |
| System | `hello_javascript` | The same in JavaScript. | [api/README.md](api/README.md#a-whole-plugin) |
| Securities | `sankey_over_time` | Which securities were in which securities account at the end of each year, as a Sankey diagram. | [sankey-over-time.md](../plugins/python/sankey_over_time/docs/sankey-over-time.md) |
| Securities | `price_check` | How complete the prices of each security are: the prices per year, the largest gaps, and the prices that are missing while shares were held. | [price-check.md](../plugins/python/price_check/docs/price-check.md) |
| Transactions | `timeline` | Every transaction on a timeline and in a table. | [timeline.md](../plugins/python/timeline/docs/timeline.md) |
| Transactions | `transaction_statistics` | When and how much money came in and went out: over time, by size, by rhythm and as a calendar. | [transaction-statistics.md](../plugins/python/transaction_statistics/docs/transaction-statistics.md) |
| Transactions | `fuzzy_search` | Searches every cell of the transactions of a period while typing, and adds up the amounts found. | [fuzzy-search.md](../plugins/javascript/fuzzy_search/docs/fuzzy-search.md) |
| Transactions | `change_log` | Lists what is new, deleted and changed since the file was opened. | [change-log.md](../plugins/python/change_log/docs/change-log.md) |
| Transactions | `sanity_check` | Lists transactions that cannot be or are worth a second look. | [sanity-check.md](../plugins/python/sanity_check/docs/sanity-check.md) |
| Net Worth | `progression` | The net worth on each day of a period, with its highest and lowest point, the largest drawdown, the longest time until a top was reached again, and an exponential curve with its gain per year. | [progression.md](../plugins/python/progression/docs/progression.md) |
| Net Worth | `nw_in_fiat_and_assets` | The net worth on each day, in the currency of the file and converted into a fund, gold or any other security that has prices. | [nw-in-fiat-and-assets.md](../plugins/python/nw_in_fiat_and_assets/docs/nw-in-fiat-and-assets.md) |
| Saving | `saving_sensitivity` | What savings grow to with compound interest, and how much the final sum depends on each entry. | [saving-sensitivity.md](../plugins/python/saving_sensitivity/docs/saving-sensitivity.md) |
| Taxes | `taxes_germany` | The German taxes on securities: the Vorabpauschale, the yearly tax on funds, the tax on every sale, dividend and interest, and what was paid for them; the losses every bank sets off against gains, and its exemption order; and which shares to sell for an amount of cash with the least tax. | [taxes-germany.md](../plugins/python/taxes_germany/docs/taxes-germany.md), the overview, with [vorabpauschale.md](../plugins/python/taxes_germany/docs/vorabpauschale.md), [loss-pots.md](../plugins/python/taxes_germany/docs/loss-pots.md), [exemption-order.md](../plugins/python/taxes_germany/docs/exemption-order.md), [tax-payments.md](../plugins/python/taxes_germany/docs/tax-payments.md), [tranches.md](../plugins/python/taxes_germany/docs/tranches.md) and [sale-optimizer.md](../plugins/python/taxes_germany/docs/sale-optimizer.md) |
| Leveraging | `leverage_key_figures` | The key figures of an account with securities bought on credit. | [leverage-key-figures.md](../plugins/python/leverage_key_figures/docs/leverage-key-figures.md) |
| Leveraging | `box_spread` | The conditions of a loan taken by selling a box spread. | [box-spread.md](../plugins/python/box_spread/docs/box-spread.md) |
| Real Estate | `private_property` | How expensive a property to live in may be. | [private-property.md](../plugins/python/private_property/docs/private-property.md) |
| Real Estate | `rental_property` | What a rented property earns that is bought with a loan. | [rental-property.md](../plugins/python/rental_property/docs/rental-property.md) |
| Fail Tests | `failing_plugin_script` | Fails on purpose. | [using-plugins-in-pp.md](using-plugins-in-pp.md#if-a-script-fails) |
| Fail Tests | `failing_plugin_html` | Returns a broken page on purpose. | [using-plugins-in-pp.md](using-plugins-in-pp.md#if-a-script-fails) |
| Fail Tests | `forbidden_access_python` | Tries on purpose what a Python plugin cannot do. | [api/README.md](api/README.md#what-a-plugin-can-do) |
| Fail Tests | `forbidden_access_javascript` | Tries on purpose what the page of a plugin cannot do. | [api/README.md](api/README.md#what-a-plugin-can-do) |

`python3 check.py` fails if a document of this folder, a document in the folder
of a plugin or a plugin of `plugins/plugins.json` is missing here.

## How the documents are written

- A document describes what is there, not how it came to be: the history is
  in the commits.
- Figures a plugin calculates are shown with a worked example that can be
  checked by hand.
- Each document of a plugin has a section **What is not covered**, and one
  document of each plugin has a table of its files. What holds for several
  plugins is in [limitations.md](limitations.md).
- A change of behavior and the change of its document belong to the same
  commit; see `AGENTS.md` for the places that must say the same.
