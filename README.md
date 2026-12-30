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
| System | `show_input` | Python | Lists all of the input, the data PP hands to the plugins, with the size and a shortened view of each section. |
| System | `save_input` | Python | Can save all of the input, the data PP hands to the plugins, as a file, to run a plugin without Portfolio Performance. Off by default. |
| System | `elements_gallery_python` | Python | Shows every graphical element once, one tab per element, with the HTML that makes it. |
| System | `elements_gallery_javascript` | JavaScript | The same gallery of graphical elements, built by a JavaScript plugin. |
| System | `hello_python` | Python | A plugin as short as possible, written in Python, to start a new one from. |
| System | `hello_javascript` | JavaScript | A plugin as short as possible, written in JavaScript, to start a new one from. |
| Transactions | `all_transactions` | Python | Every transaction of the file: on a timeline with one row per type, and in a table. |
| Transactions | `search_transactions` | JavaScript | Searches every cell of the transactions of a period while a word is typed, a mistyped one too, and adds up the amounts found. |
| Transactions | `changes_since_start` | Python | Which transactions are new, deleted or changed since the file was opened, with the values before and now. |
| Transactions | `sanity_check` | Python | Checks every transaction of the file and lists what cannot be, like more shares sold than held or a transfer without its other account, and what is worth a second look. |
| Net Worth | `progression` | Python | The net worth on each day of a period, with its highest and lowest point, the largest drawdown, the longest time until a top was reached again, and an exponential curve with its gain per year. |
| Net Worth | `nw_in_fiat_and_assets` | Python | The net worth on each day from the first to the last transaction, in the currency of the file and converted into any security that has prices, for example a fund or gold. |
| Taxes | `taxes_germany` | Python | The German taxes on securities: the Vorabpauschale of every fund, the tax on every sale and what was paid for both, the losses of every bank, and which shares to sell for an amount of cash with the least tax. |
| Leveraging | `leverage_key_figures` | Python | The key figures of an account with securities bought on credit: leverage, margin, excess liquidity, and how far prices may fall before positions are sold. |
| Leveraging | `box_spread` | Python | The conditions of a loan taken by selling a box spread: what is received, what is paid back, and the interest rate per year. |
| Fail Tests | `failing_plugin_script` | Python | Fails on purpose, to check the error page of a failed run. |
| Fail Tests | `failing_plugin_html` | Python | Returns invalid HTML on purpose, to check the error page of a broken page. |
| Fail Tests | `forbidden_access_python` | Python | Tries on purpose what a Python plugin cannot do, and lists what was blocked. |
| Fail Tests | `forbidden_access_javascript` | JavaScript | Tries on purpose what the page of a plugin cannot do, and lists what was blocked. |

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
and `chartjs-plugin-zoom/` (both MIT) the charts, and `fuse.js/` (Apache-2.0)
finds mistyped words for the plugin `search_transactions`. The Python for the
plugins is Pyodide (MPL-2.0), in `runner/pyodide/` of the overlay. See the files
in these folders.
