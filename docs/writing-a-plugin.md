# Writing a plugin

A plugin is a script in a folder of its own. Portfolio Performance (PP) hands it one JSON
document with the data it needs, and shows the HTML page the script produces. The
[README](../README.md#adding-a-new-plugin) lists how each kind of file is run.
What PP hands to a plugin and what a plugin hands back is described in
[api/](api/README.md). This page describes how a plugin is added to PP and
how the plugins here are built. The other documents are listed in
[README.md](README.md).

## In short

1. Make a folder `plugins/<language>/<name>/` with the entry script
   `<name>.py` or `<name>.js`. The quickest way is to copy
   `plugins/python/hello_python/` or `plugins/javascript/hello_javascript/` and
   to rename the folder and the script. The script gets the input and returns
   a page: see [api/](api/README.md).
2. Say in the file `plugin.json` of the folder what the plugin is and needs:
   see [The settings of a plugin](api/plugin.md#the-settings-of-a-plugin).
   Add the folder to a group in `plugins/plugins.json`: see
   [The list of the plugins](#the-list-of-the-plugins).
3. In PP, close the file and open it again: the plugin is in the sidebar.
   After a change of the script, opening its page again is enough.
4. Decide whether the plugin is self-contained or uses the shared files: see
   [Self-contained or not](#self-contained-or-not). With the
   graphical elements, the page looks like PP: see
   [Graphical elements](#graphical-elements).

A plugin that is not to be kept in Git goes into `local/plugins/`: see
[Plugins that Git ignores](#plugins-that-git-ignores). For one that is kept, also:

5. Keep parsing, calculating and rendering apart, with the texts of the page
   in `rendering/labels.py`, and write unit tests in `tests/`: see
   [Three stages](#three-stages) and [Python](#python).
6. Add a row to the table of plugins in the README and to the one in
   [README.md](README.md) of this folder. What only this plugin does is
   described in its own folder, in `docs/`, like
   [progression.md](../plugins/python/progression/docs/progression.md).
7. Run `python3 check.py`: see [Tests](#tests).

## Self-contained or not

A plugin can be self-contained: everything it needs is in its folder, and
`plugins/shared/` might as well not exist. It then keeps working whatever
changes there. What every plugin needs comes from PP itself: the input, the
colors and the font, keeping the state and showing errors.

`plugins/shared/` has what several plugins need: graphical elements, the parsed
input and calculations. A plugin that uses it says
so in its `plugin.json`:

| `uses_shared` | JavaScript | Python |
|---|---|---|
| `true` | PP puts the shared files into the page | the script finds the modules of `plugins/shared/python/`: `from parse import read_document` |
| `false` | PP puts none of them into the page | the shared files are not there |

Two rules hold for every plugin:

- It never uses a file of another plugin. What two plugins need goes into
  `plugins/shared/`, or each has its own copy.
- Everything it brings is in its folder: libraries, style sheets, data.

`plugins/python/hello_python/` and `plugins/javascript/hello_javascript/` are the
smallest self-contained plugins.

### The version of the shared files

The shared files are a part of the plugin system with a version of their own,
beside [the one of the whole repository](patching-and-building.md#the-version-of-the-repository):
`plugins/shared/version.json` has it, `0.7.1` at present. A plugin that uses them
says in `shared_version` for which version it was written. If it were 1.2.0 in
`version.json`:

| `shared_version` | Fits | Why |
|---|---|---|
| `1.0.0`, `1.2.0` | yes | everything it knows is still there |
| `1.3.0` | no | it may use something that was added later: `plugins/shared/` must be updated |
| `2.0.0` | no | the same |
| `0.9.0` | no | something it uses may have been changed or removed: the plugin must be adapted |

PP leaves out a plugin that does not fit, and the page behind **Plugins** says
which of the two must be done. A self-contained plugin always fits.

What a plugin may use, and what the version therefore stands for:

- Python: the names in `__all__` of `parse`, `calculate` and `render`, with
  the fields and parameters they have, and the names of
  `render.transaction_cells`.
- JavaScript: the functions of `ppParse`, `ppReferences` and `ppRender`, and
  `ppFields`.
- The graphical elements with their attributes, classes and events, as
  described in [plugins/shared/web/README.md](../plugins/shared/web/README.md),
  and `assets.json`, which names their files.

Everything else, such as the modules inside these packages and names that
start with `_`, may change at any time.

A change in `plugins/shared/` raises the version with it, and adds the new one
to `history`:

| Change | Version |
|---|---|
| something of the list above was changed or removed, so that a plugin may have to be adapted | the first number goes up, `2.0.0` after `1.3.0`; all plugins of the repository are adapted and say the new version |
| something was added to it | the second number goes up by one, `1.4.0` after `1.3.0`, and `0.10.0` after `0.9.0`; the plugins that use what was added say the new version |
| an error was corrected, or something else was changed | the third number goes up by one, `1.3.1` after `1.3.0` |

The other fields of the file are for people:

| In `version.json` | Meaning |
|---|---|
| `description` | what the folder is |
| `input_version` | the [version of the input](api/input.md#the-version-of-the-input) that `parse` reads |
| `libraries` | the third-party libraries in `plugins/shared/web/vendor/` and their versions |
| `history` | the versions, the latest first, each with its `date` and what `changes` it brought |

`check.py` compares them with the files. PP reads only `version`.

## One folder per plugin

`plugins/` has one folder per language, and in it one folder per plugin. The
name of the folder is the name of the plugin, and the entry script has the
same name:

```
plugins/python/taxes_germany/taxes_germany.py
plugins/python/taxes_germany/plugin.json
plugins/javascript/fuzzy_search/fuzzy_search.js
plugins/javascript/fuzzy_search/plugin.json
```

The name is what PP tells plugins apart by. No two plugins may have the same,
not even in the folders of two languages, and a difference in upper and lower
case is none. PP leaves out the second one of a name and says so on the page
behind **Plugins**.

### The list of the plugins

`plugins/plugins.json` says which plugins PP shows, in which groups and in
which order. PP does not search the folders. To appear in PP, a plugin is
added to the `plugins` of a group, by its folder as seen from the list:

```json
{
  "groups": [
    {
      "display_name": "Taxes",
      "description": "Taxes on securities, calculated from the data in Portfolio Performance.",
      "plugins": [
        "python/taxes_germany"
      ]
    }
  ]
}
```

| Field | Meaning |
|---|---|
| `display_name` | what PP calls the group, in the sidebar and in the overview |
| `description` | shown on the page of the group: what its plugins are about, without naming one of them, so that it still fits when a plugin is added |
| `plugins` | the folders of the plugins of the group |

The page of a group shows its name and its description. A group has no
folder of its own, and the folder of a plugin does not say which group it is
in. Every plugin is in exactly one group, and every group has a name of its
own. `check.py` wants a description and at least one plugin. PP needs neither:
without a description the page is empty below the name, and a group without
plugins is named in the overview only.

After a change of the list or of a `plugin.json`, close the file in PP and
open it again; PP needs no restart and no rebuild.

A plugin PP cannot use, for example one without `plugin.json`, without a
script in it, in another language, with a section that does not exist or for
another version of the [input](api/input.md#the-version-of-the-input) or of the
shared files, is left out, and so is a group without `display_name` or without
`plugins`. The page behind **Plugins** names what was left out and
what is wrong with it; the other groups and plugins are still offered.

### Plugins that Git ignores

A plugin that is not to be kept in Git, for example to try something, goes into
`local/plugins/`, which Git ignores. The folder has a list of its own:

```
local/plugins/plugins.json
local/plugins/my_deposit_goal/plugin.json
local/plugins/my_deposit_goal/my_deposit_goal.py
```

- The list has the same form as `plugins/plugins.json`, and it names the
  folders as seen from itself: `"plugins": ["my_deposit_goal"]`.
- A group with the `display_name` of a group of the repository is that group:
  the plugins are shown below the others in it. Other groups come after those
  of the repository.
- There are no folders for the languages.
- With `"uses_shared": true`, a plugin gets the files of `plugins/shared/` like
  any other. To run a Python plugin without PP, name the folder:
  `PYTHONPATH=plugins/shared/python python3 -B local/plugins/my_deposit_goal/my_deposit_goal.py < local/save_input/output/input.json`.
- The name must differ from every other plugin, those of the repository
  included, and must not be `plugins`. A prefix of its own (`my_`) keeps it from meeting a later one.
- `check.py` does not look into the folder.

To remove such a plugin, take it out of the list and delete its folder. What
it kept and wrote stays in its other folder, `local/my_deposit_goal/`, until
that is deleted.

### The folder local/

`local/` is the workspace folder of PP until
[another one is chosen](using-plugins-in-pp.md#the-two-folders). What the
documents say about `local/` then holds for that folder, except that Git ignores
only `local/` itself.

`plugins/` holds nothing but the files of the repository. Whatever belongs to
one copy of the repository alone is in `local/`, which is made on first use
and which Git ignores. The tab **Workspace** of the page behind **Plugins**
lists its files:

| In `local/` | Written by | Content |
|---|---|---|
| `sidebar.json` | PP | `hidden`: the names of the plugins that are not checked in the overview. A plugin that is not named there is in the sidebar, so a new one is shown at once. |
| `<name>/state/state.json` | PP | the state of the plugin of this name, if it is stateful, see [Keeping what is entered](api/plugin.md#keeping-what-is-entered) |
| `<name>/output/` | PP | the files a Python plugin leaves, see [Files of a Python plugin](api/plugin.md#files-of-a-python-plugin). Only `save_input` can have one, if you allow it: `input.json`, see [Running a plugin without PP](#running-a-plugin-without-pp) |
| `plugins/` | you | plugins that Git ignores, see above |
| `check-.../` | `check.py` | the folder in which one plugin runs alone; deleted at the end. If `check.py` was cut off, it stays and can be deleted. **Workspace** shows only its name |

Because the states are apart from the plugins, the folder of a plugin can be
replaced by a newer one without losing anything. Deleting `local/` deletes
what was entered in all plugins. If `sidebar.json` is broken, every plugin is
shown, and the page behind **Plugins** says what is wrong.

## What PP shows around a page

Above the page of a plugin, PP shows the name of the plugin, its description
from `plugin.json` and the status of the run, for a stateful plugin the
buttons **Show state** and **Reset state** below it, and then a horizontal
line.
The page of a plugin therefore starts with its content: no heading that
repeats the name, and not the name of the file.

PP shows a page only once the browser has drawn it; until then the
background of PP is seen. A browser paints white first, which would be a
white flash in the dark theme. For this, PP adds a small script to the head
of every page, next to the colors and the font.

## Three stages

Every plugin here separates parsing, calculating and rendering.

| Stage | Does | Must not |
|---|---|---|
| Parsing | turns PP's JSON into objects of the language | add up, filter or judge |
| Calculating | derives the figures from the parsed objects | touch JSON or HTML, format anything |
| Rendering | turns the figures into the page | calculate |

Code that several plugins of one language need is in `plugins/shared/<language>/`.
The plugins of this repository use it, except for `hello_python` and
`hello_javascript`, which show the shortest way, and those that fail on purpose.
The graphical elements in `plugins/shared/web/` are shared by all languages.

## Python

| Stage | Where |
|---|---|
| Parsing | `plugins/shared/python/parse/` |
| Calculating | `calculating/` of the plugin; what several plugins calculate alike is in `plugins/shared/python/calculate/` |
| Rendering | `rendering/` of the plugin, built on `plugins/shared/python/render/` |

`parse` and `render` are shared by all Python plugins: every plugin gets the
same document, and every page is built from the same elements. A plugin that
reads further input of its own puts that into a `parsing/` folder next to its
other two.

`calculate` is shared by the plugins that follow the shares of a security
through the transactions: `in_booking_order` is the order in which the
transactions are booked, `changes_of` the shares a transaction brings into a
securities account or takes out of it, and `take` first in, first out.
`fees_of` and `taxes_of` add up what is in the amount of a transaction.
`calculate_net_worth` is what the whole file is worth on each of the days
`days_of` returns.
`render.transaction_cells` writes a transaction as the cells of a table and,
with `details`, as the details of an entry on a timeline, with the names and
the colors of the types and the headings of the columns, for every plugin that
lists transactions. Such a list has the latest transaction on top.

The entry script of a plugin only connects the stages:

```python
document = read_document(sys.stdin)                                  # parsing
results = calculate(document)                                        # calculating
sys.stdout.write(render_page(results, document.gui, document.file))  # rendering
```

`plugins/python/sanity_check/` is an example of this: it is built on the shared
`calculate`, with one module per group of checks in `calculating/`. What it
checks is described in
[sanity-check.md](../plugins/python/sanity_check/docs/sanity-check.md).
`plugins/python/taxes_germany/` is an example of a large one: `calculating/` has one
folder or module per step of the calculation, `rendering/` one module for the page
as a whole and one per tab, its name ending in `_tab`. Where everything is says
[taxes-germany.md](../plugins/python/taxes_germany/docs/taxes-germany.md#where-the-code-is).

A page can contain fields to type into. A figure that is to follow such a
field at once must be calculated in the page, by a script; the Python script
sees what was entered only at its next run. `taxes_germany` keeps the stages apart
there too: the scripts in its `calculating/` get figures and return figures and
know nothing of the page, those in `rendering/` read the fields and write the
results. `page()` of the shared library takes the styles and
scripts of a plugin as text (`styles`, `scripts`) and puts them into the page
after those of the graphical elements.

`plugins/python/box_spread/` is an example of a page where everything follows
what is entered, its charts included: Python makes the fields and the empty
places, and the two scripts of the page do the rest.
`plugins/python/leverage_key_figures/` is built the same way. Both leave
three things to `plugins/shared/web/pp-fields.js`: writing and reading figures
with the separators of PP, fields that start with what was entered the last
time and keep what is entered as the state of the plugin, and handing new
figures to a chart. `page()` adds the file to a page if one of the scripts of
the plugin calls `ppFields(`; the comment at the top of the file says how it
is used.

`plugins/python/taxes_germany/` shows how several tabs follow the same fields:
`rendering/page.js` calculates everything again after each change, and hands the
results to the script of every tab.

What the document contains is described in [api/input.md](api/input.md).

### Tests

```sh
python3 -B -m unittest discover -s plugins/shared/python/tests
python3 -B -m unittest discover -s plugins/python/taxes_germany/tests
```

The shared code and most Python plugins have their own tests, which use the
example of the input, `docs/api/input.example.json`, or make their own.
`hello_python`, the two plugins that fail on purpose and the JavaScript plugins
have none.

`python3 check.py`, in the folder of the repository, runs all of them. It
also runs every Python plugin of `plugins/plugins.json` with this example.
Both happen in a folder with this one plugin alone, without
`plugins/shared/` if the plugin says that it is self-contained: a file it
takes from elsewhere is missing there. `check.py` also checks that the list,
the folders, the README and the list of the documents agree.

A calculation that runs in the page can be tested as well, if its script uses
nothing of a browser: `run_scripts` of `plugins/shared/testing/page_scripts.py`
runs such scripts with `node` or `gjs`. Without either these
tests are skipped, and `check.py` says so. `taxes_germany`, `nw_in_fiat_and_assets`,
`progression`, `box_spread`, `leverage_key_figures`, `private_property`,
`rental_property`, `saving_sensitivity`, `sankey_over_time` and `transaction_statistics` have such tests.
`box_spread`, `private_property`, `rental_property` and `saving_sensitivity` also test the script that writes
the figures, with a small stand-in for the page (`tests/page.js`). `builders.py`
beside `page_scripts.py` makes securities, transactions and exchange rates for
tests in one line each.

For a plugin that calculates, the example is not enough.
`testfiles_pp/` contains files to open in PP, with purchases, sales and
transfers over many years, and what must come out of them: see
[testfiles.md](testfiles.md).

### Running a plugin without PP

The plugin `save_input` can write the input PP hands to a plugin into
`local/save_input/output/input.json`. It saves nothing by default. To allow it,
change the setting in `plugins/python/save_input/plugin.json` by hand:

```json
"specific_settings": {
  "save_to_file": true
}
```

Then open the plugin in PP. The file has line breaks and indentation so that it
can be read. Pass it on stdin:

```sh
cd local/save_input/output
python3 -B ../../../plugins/python/taxes_germany/taxes_germany.py < input.json > page.html
```

Opened in a normal browser, the page uses the light theme, because PP's colors
are missing there.

`input.json` contains all data of the file that was open in PP. Git ignores
it; do not pass it on by accident. Set `save_to_file` to `false` again when you
are done, otherwise the file is replaced each time the plugin is opened, with
the data of whatever file is open then. `check.py` fails as long as it is
`true`, so that it does not get into the repository.

## JavaScript

A JavaScript plugin runs inside the page, in the browser that is part of PP.
PP builds the page around the script, in this order:

1. PP's colors and font, as for every page.
2. If the plugin uses the shared files: the styles and scripts of the
   graphical elements in `plugins/shared/web/`, then every `.js` file of
   `plugins/shared/javascript/` and the folders in it, in the alphabetical
   order of their paths.
3. Every `.css` and every other `.js` file in the folder of the plugin and the
   folders in it, in the alphabetical order of their paths. Left out are the
   folder `tests/`, every folder `__pycache__/`, everything whose name starts
   with a dot, and links.
4. The entry script of the plugin.

| Stage | Where |
|---|---|
| Parsing | done by PP: the input is the global object `ppInput`, with the fields described in [api/input.md](api/input.md); `plugins/shared/javascript/parse/` follows its references |
| Calculating | `calculating/` of the plugin; what several plugins calculate alike is in `plugins/shared/javascript/calculate/` |
| Rendering | `rendering/` of the plugin, built on `plugins/shared/javascript/render/` and `plugins/shared/web/` |

Beyond [how a JavaScript script runs](api/plugin.md#how-a-javascript-script-runs)
and [what does not work in a page](api/plugin.md#what-does-not-work-in-a-page):

- The files are run as plain scripts, not as modules, so they cannot `import`
  each other. What a file offers to the others it puts into one global
  object, `window.transactionSearch = (function () { ... return { search };
  })();`. A `const` or `let` outside of a function is not visible in the other
  files. A file that uses another one only inside its functions does not
  depend on the order.
- Every plugin has a page of its own: its global names cannot collide with
  those of another plugin.
- Code for several plugins goes into `plugins/shared/javascript/`, which has
  the folders of `plugins/shared/python/`. Each file there offers one global
  object:
  - `parse/transactions.js` offers `ppParse`, whose `transactions(input)`
    returns the transactions with their security and accounts as objects
    instead of a `uuid`,
  - `calculate/references.js` offers `ppReferences` with the codes that refer
    to a transaction, see [references.md](references.md),
  - `render/elements.js` offers `ppRender`, with one function per graphical
    element (`table`, `tabs`, `chart`, ...). They have the names and the
    meaning of the functions of the Python library and return nodes of the
    page.
- An error that the script does not catch is shown in a box at the top of the
  page, and the files after the one that failed do not run. What was built
  before the error stays visible below.
- The script runs once, when the page is opened, with the data as it is then.

`plugins/javascript/elements_gallery_javascript` uses every function of
`ppRender` once. `plugins/javascript/fuzzy_search` uses `ppParse` and
`ppReferences`. It is an example of a plugin of several files, with its
calculating and rendering in folders like a Python plugin, and of a page that
follows what is typed: it searches the transactions on every key,
which only a script inside the page can do. The search itself is done by the
library Fuse.js, see "Graphical elements" below.

There are no tests for the JavaScript plugins, and nothing here runs them
without PP.

## Graphical elements

`plugins/shared/web/` holds the elements a page is built from: text, tiles,
tables, notices, panels, inputs, a time filter, tabs, dialogs, a zoomable
timeline and charts. They are plain HTML, CSS and JavaScript, so a plugin in any
language can use them.
[plugins/shared/web/README.md](../plugins/shared/web/README.md) lists them
with their HTML and with the functions of the Python and the JavaScript
library. `plugins/python/elements_gallery_python` shows them all in PP, one
tab per element, each with the HTML that makes it;
`plugins/javascript/elements_gallery_javascript` is the same page built in
JavaScript.

The files of the elements must be part of the page. Which files these are is
written down once, in `plugins/shared/web/assets.json`:

- A Python plugin gets them through `render.page()`.
- A JavaScript plugin gets them from PP, with `"uses_shared": true`.

Both leave out the files of the timeline, of the charts, of the Sankey diagram
and of the time filter unless the plugin uses them. `render.page()` looks for
the tag in the page. PP looks at the text of the scripts of the plugin: for the
name of the tag
(`pp-timeline`, `pp-chart`, `pp-sankey`, `pp-period`) or a call of the library
(`.timeline(`, `.chart(`, `.sankey(`, `.periodFilter(`).

The charts are drawn by Chart.js and the timeline by vis-timeline, and
d3-sankey finds the places in a Sankey diagram. All are stored in
`plugins/shared/web/vendor/`, so a page loads nothing from the internet.

The same folder holds Fuse.js, which finds text that is nearly what was
asked for. It belongs to no element: a JavaScript plugin calls it itself,
with `new Fuse(`, and PP then puts the library into the page before the
script, as `assets.json` says. A further library is added the same way: its
files and its license into a folder of `vendor/`, with a `README.md` like
the ones there, and an entry in `assets.json`. A library that only one plugin
needs can also be in the folder of that plugin.

PP's own controls cannot be placed in a page: they are native widgets, not
HTML. What a page takes over from PP is the theme. PP adds its colors and its
font to every page as CSS variables (`--pp-background`, `--pp-foreground`,
...), and the elements are drawn with them. A page that sets no colors of its
own therefore looks like PP without doing anything.
