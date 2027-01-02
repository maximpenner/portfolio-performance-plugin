# portfolio-performance-plugin

<p align="center">
  <img src="docs/pics/screenshot.png" style="width: 95%; background-color: transparent;" alt="screenshot.png"/>
</p>

This repository extends [Portfolio Performance](https://github.com/portfolio-performance/portfolio) (PP) with a plugin system. Each plugin has its own page in PP. Every time a user opens it, the following steps occur:

1. PP looks up in the plugin's settings file (`plugin.json`) which portfolio data it needs.
2. PP builds a JSON document that contains only the requested data. If the plugin is stateful, its last known state is included.
3. PP runs the plugin's script (Python or JavaScript) with the JSON as read-only input. The script runs in a sandbox: it cannot access the network, read or write any files on the computer, start other programs, access other plugins, or change the portfolio.
4. The script does its calculations and returns HTML, which PP shows as the page.
5. If the plugin is stateful, the page sends what the user enters back to PP, which keeps it for the next time the plugin is opened.

PP must be [patched once before it is built](#patching-and-building), using the script `apply.sh`. After that, plugins can be edited, added, or removed without having to rebuild or even restart PP.

## Table of Contents

1. [Directories and Files](#directories-and-files)
2. [Patching and Building](#patching-and-building)
3. [Existing Plugins](#existing-plugins)
4. [Adding a new Plugin](#adding-a-new-plugin)
5. [License](#license)

## Directories and Files

```
    ├─ apply.sh                   applies the overlay
    ├─ build.sh                   builds PP, Maven and its downloads stay in the checkout
    ├─ make-launchers.sh          writes launchers for the built PP into bin/ (optional)
    ├─ check.py                   checks the repository without PP
    ├─ VERSION                    version of this repository
    ├─ UPSTREAM                   PP version the overlay was tested against
    ├─ LICENSE                    Eclipse Public License 1.0
    ├─ AGENTS.md                  rules for coding agents
    ├─ CLAUDE.md                  refers to AGENTS.md
    ├─ docs/                      documentation, listed in docs/README.md
    │  └─ api/                    what PP hands to a plugin and gets back: description, definitions, example
    ├─ testfiles_pp/              files to open in PP, and what must come out of them
    ├─ patches/                   changes to existing PP files
    ├─ overlay/                   new files, in the folder structure of PP
    │  ├─ name.abuchen.portfolio.ui/src/name/abuchen/portfolio/ui/plugins/
    │  │  ├─ view/                the pages in PP: overview of the plugins, one page per group and per plugin
    │  │  ├─ input/               builds the JSON document from PP's data
    │  │  ├─ runner/              runs a Python script, with the Python in pyodide/
    │  │  ├─ check/               checks that a script returned a valid HTML page
    │  │  ├─ page/                the sandbox around a plugin; built-in pages: overview, errors, page around a JavaScript plugin
    │  │  ├─ theme/               PP's colors and font for the page
    │  │  ├─ state/               keeps the state of a plugin, the files it writes and the view of its page
    │  │  └─ registry/            reads the list of plugins, their settings and the shared files
    │  └─ name.abuchen.portfolio.ui.tests/   unit tests of the plugin system
    ├─ plugins/
    │  ├─ plugins.json            the groups in the sidebar and the plugins in them
    │  ├─ python/                 one folder per plugin, with its settings in plugin.json
    │  ├─ javascript/             one folder per plugin, with its settings in plugin.json
    │  └─ shared/                 what several plugins use
    │     ├─ version.json         version of the shared files, what is in them and their history
    │     ├─ python/              shared code of the Python plugins
    │     │  ├─ parse/            PP's JSON as Python objects
    │     │  ├─ calculate/        booking order, share changes, first in first out, fees and taxes, currencies, net worth, references
    │     │  ├─ render/           page, elements, number formats
    │     │  └─ tests/
    │     ├─ javascript/          shared code of the JavaScript plugins
    │     │  ├─ parse/            transactions of PP's JSON
    │     │  ├─ calculate/        references
    │     │  └─ render/           elements
    │     ├─ web/                 graphical elements (HTML, CSS, JavaScript)
    │     │  └─ vendor/           third-party libraries
    │     └─ testing/             for tests: runs the scripts of a page outside of it, makes securities and transactions
    └─ local/                     created on first use, ignored by Git: state and output of each plugin, sidebar choice, own plugins
```

## Patching and Building

This procedure assumes a Linux build machine (tested on Ubuntu 24.04.5 LTS). The build is kept local in portfolio/.

```sh
# download both repos side by side
git clone https://github.com/portfolio-performance/portfolio.git
git clone https://github.com/maximpenner/portfolio-performance-plugin.git

# use the PP version the overlay was tested against
git -C portfolio checkout "$(sed -n 's/^commit: *//p' portfolio-performance-plugin/UPSTREAM)"

# patch
portfolio-performance-plugin/apply.sh portfolio

# rebuild PP; Maven and its downloads stay in portfolio/.local-build/
portfolio-performance-plugin/build.sh portfolio

# optional: launchers for the built PP in portfolio/bin/
portfolio-performance-plugin/make-launchers.sh portfolio
```

The build needs a Java 25 JDK, in `JAVA_HOME` or as `java` on the path. Running `apply.sh` twice gives the same result as running it once. To remove the overlay, reset the checkout with git:

```sh
cd portfolio
git reset --hard
git clean -fd
```

`UPSTREAM` names the PP version the overlay was last tested against. If PP changes the patched lines, `apply.sh` stops before touching the checkout.

## Existing Plugins

There is one folder per language in `plugins/`, and in it one folder per plugin. PP lists the plugins in the sidebar section **Plugins**, in the groups and the order of `plugins/plugins.json`.

How to use them in PP: [docs/using-plugins-in-pp.md](docs/using-plugins-in-pp.md). All documents: [docs/README.md](docs/README.md).

| Group | Plugin | Language | Purpose |
|---|---|---|---|
| System | `show_input` | Python | Shows all the data that Portfolio Performance can pass to a plugin, section by section. A plugin only receives the sections it asks for. |
| System | `save_input` | Python | Saves the data that Portfolio Performance passes to plugins, so that you can run a plugin on its own. Nothing is saved until you allow it in the plugin.json of this plugin. |
| System | `elements_gallery_python` | Python | Shows every graphical element a plugin can use, with the HTML that creates it. |
| System | `elements_gallery_javascript` | JavaScript | Shows every graphical element a plugin can use. It is the same gallery as the Python one, built with JavaScript. |
| System | `hello_python` | Python | The shortest possible plugin in Python. Use it as a starting point for your own. |
| System | `hello_javascript` | JavaScript | The shortest possible plugin in JavaScript. Use it as a starting point for your own. |
| Securities | `sankey_over_time` | Python | Shows as a Sankey diagram which securities were in which securities account at the end of each year, and how much was bought, sold and moved in between. |
| Securities | `price_check` | Python | Shows how complete the prices of each security are: the number of prices per year, the largest gaps between prices, and where prices are missing while you held shares. |
| Transactions | `timeline` | Python | Shows every transaction in the file, on a timeline and in a table. |
| Transactions | `transaction_statistics` | Python | Shows when and how much money came in and went out: withdrawals, deposits, purchases, sales, dividends, interest, fees and taxes, over time, by size, by rhythm and as a calendar. |
| Transactions | `fuzzy_search` | JavaScript | Searches your transactions while you type, even if you mistype a word, and adds up the amounts found. |
| Transactions | `change_log` | Python | Shows which transactions were added, deleted or changed since you opened the file, with the values before and now. |
| Transactions | `sanity_check` | Python | Checks every transaction for errors, such as selling more shares than you hold, and for anything that deserves a second look. |
| Net Worth | `progression` | Python | Shows your net worth over time, with its highest and lowest point, the largest drawdown, the longest time below a previous top, and an exponential curve with its yearly gain. |
| Net Worth | `nw_in_fiat_and_assets` | Python | Shows your net worth over time in two ways: in the currency of the file, and in units of a security you choose, such as a fund or gold. |
| Saving | `saving_sensitivity` | Python | Calculates what your savings grow to with compound interest, and shows how much the final sum changes with the saving rate, the interest rate, the initial sum, the duration and the time of the payments. |
| Taxes | `taxes_germany` | Python | Calculates the German taxes on your securities: the Vorabpauschale of each fund, the tax on each sale, dividend and interest, what you have already paid, and the losses and the exemption order at each bank. When you need cash, it finds the sale with the least tax. |
| Leveraging | `leverage_key_figures` | Python | Shows the key figures of a margin account: leverage, margin, excess liquidity, and how far prices can fall before positions are sold. |
| Leveraging | `box_spread` | Python | Calculates the loan you get by selling a box spread: what you receive, what you pay back, and the interest rate per year. |
| Real Estate | `private_property` | Python | Calculates how expensive a property to live in may be: from your income, your costs and your equity to the loan you can pay and the highest purchase price, with the loan year by year. |
| Real Estate | `rental_property` | Python | Calculates what a property earns that you buy with a loan, rent out and sell again: the loan, the rent, the taxes and the cash flow of each year, the gain and the return on your equity. |
| Fail Tests | `failing_plugin_script` | Python | Fails on purpose, to test the error page. |
| Fail Tests | `failing_plugin_html` | Python | Returns invalid HTML on purpose, to test the error page. |
| Fail Tests | `forbidden_access_python` | Python | Tries things a Python plugin is not allowed to do, and lists what was blocked. |
| Fail Tests | `forbidden_access_javascript` | JavaScript | Tries things the page of a plugin is not allowed to do, and lists what was blocked. |

## Adding a new Plugin

A plugin is a script in a folder of its own. PP hands it one JSON document with the data it needs, and shows the HTML page the script produces. Nothing has to be installed for it. The file ending decides how the script is run:

| File ending | Language | Run by |
|---|---|---|
| `.py` | Python | the Python that is part of PP ([Pyodide](https://pyodide.org)), standard library only |
| `.js` | JavaScript | the browser inside PP that shows the page |

What PP hands to a plugin and what it expects back, with a whole plugin of a few lines: [docs/api/README.md](docs/api/README.md). How a plugin is structured and registered: [docs/writing-a-plugin.md](docs/writing-a-plugin.md).

## License

Eclipse Public License 1.0, the same as Portfolio Performance. See `LICENSE`.

`plugins/shared/web/vendor/` holds third-party libraries under their own
licenses: `vis-timeline/` (Apache-2.0 or MIT) draws the timeline, `chart.js/`
and `chartjs-plugin-zoom/` (both MIT) the charts, `d3-sankey/` and `d3-array/`
(both BSD-3-Clause) the Sankey diagram, and `fuse.js/` (Apache-2.0)
finds mistyped words for the plugin `fuzzy_search`. The Python for the
plugins is Pyodide (MPL-2.0), in `runner/pyodide/` of the overlay. See the files
in these folders.
