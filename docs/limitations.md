# Status and limitations

The plugin system is a draft.

## Plugins in Portfolio Performance

- The built PP contains the path of the overlay checkout it was patched from.
  It finds the plugins only while the checkout stays there.
- A PP that was built from its source code cannot use the price source **Portfolio
  Performance (built-in)**. This source needs a login, and what PP needs for it is only in
  the released versions: "Unable to authenticate (application is not configured
  correctly)". The other price sources need no such login.
- A plugin runs every time its page is opened. Coming back to a page shows
  the tab, the open sections and the sorting of its tables as they were left,
  as long as the file stays open. Everything else is reset: the position of a
  timeline, how far the page was scrolled, what was typed into a field. Across
  starts of PP only what the page of a stateful
  plugin hands to `ppSaveState` is kept.
- A page finds its elements again by their place. After the data has changed,
  a section can therefore be open that shows something else than the one that
  was opened.
- The view of a stateless plugin cannot be put back by hand; closing the file
  does it.
- A plugin has one state for all files, and **Reset state** deletes all of
  it.
- A plugin does not run again while its page stays open, also not when the
  data changes. Open the page again for that.
- The list of plugins is read when a file is opened and when a checkbox of the
  overview is clicked, for the file in which it was clicked. Other open files
  keep their entries until then. Only another plugin folder or workspace folder
  is read for all open files at once.
- The plugin folder and the workspace folder that were chosen hold for every
  patched PP of the same user.
- `testfiles_pp/verify.py` looks for the input of `save_input` in `local/` of the
  repository. With another workspace folder, name the file.
- Which plugins are in the sidebar holds for every file.
- What a plugin that was removed kept stays in its folder in `local/`, and a
  plugin that is renamed starts without its state.
- A group in the sidebar cannot be closed: its plugins that are checked in the
  overview are always listed below it.
- The check of a returned page finds broken HTML, not a page that looks
  wrong, and not errors of JavaScript inside the page. Its messages come from
  the HTML parser and are technical.
- Texts are English only.
- That the browser of a plugin was ended, for example because it used too much
  memory, is noticed on Linux only. Elsewhere the last picture of a page would
  stay, and a Python plugin would be "Running..." until its time limit and one
  more minute are over.
- On Linux, the browser process that was started first stays until PP is
  closed: SWT, the library PP draws its windows with, never releases it.
  Usually it is the one that runs Python, which stays anyway. If the sidebar
  shows no Python plugin, it is the one of the first page, with the memory it
  took. The page in it is over once it is left.
- Many laptops have a second graphics chip, which sleeps while nothing uses it.
  On Linux, the browser would wake one of NVIDIA for every page, which takes
  more than a second. The browsers of PP are therefore told not to ask for it,
  if another chip draws the screen. A second chip of another maker was not
  tried.
- Tried on Linux only.
- `apply.sh` avoids what the older bash of macOS lacks, and under Git Bash on
  Windows it hands PP the path in the form Windows uses. Neither was tried.
- `build.sh` keeps Maven and its downloads in the PP checkout, and what the
  browser of the unit tests stores. This was tried on Linux only.
- Escape does not close the window of a `<pp-dialog>` in PP: the key does not
  reach the page (tried on Linux). Its button and a click beside it do.

## Data handed to a plugin

- The JSON document has a [version](api/input.md#the-version-of-the-input), and a
  plugin says for which one it was written. The form of `plugin.json` and the
  functions for the page have none.
- Not handed over: images stored in attributes, the client filter selected in
  a view, and the state of other views (sorting, selection, open tabs).
- The calculated sections always cover the whole file, with FIFO as cost
  method.
- Some getters of PP create an empty object where the file has none, which PP
  then saves. The input reads these fields without their getter
  (`input/StoredField.java`): the attributes of a security, of a securities
  account, of a cash account and of an investment plan, the events and
  properties of a security, the columns and the configuration of a dashboard
  and the configuration of its widgets. If a later PP renames one of
  them, the section fails and is listed under `errors`.

## Python plugins

- A plugin has the standard library of Python only, without threads, other
  programs, connections, time zones and [some modules](api/plugin.md#how-a-python-script-runs)
  such as `tkinter`. A package that is not written in Python alone cannot be
  used.
- The Python in PP is not the one a plugin is tested with outside of PP. Two
  versions can differ in details.
- When the first file is opened, PP starts Python in the background, if the
  sidebar shows a Python plugin. On the computer this was tried on, that took
  about three seconds; a plugin that is opened earlier waits for it. After a
  script was stopped by its time limit, or its page was left after more than
  six seconds, the next plugin starts Python anew and waits as well.
- Every run has a Python of its own. The next one is started about a second
  after a run. A plugin that is opened earlier waits some tenths of a second
  for it.
- WebKit, the browser on Linux and macOS, cannot stop a script in the middle of
  a single call of the library, for example a regular expression that takes
  for ever. If its page is left within six seconds, it keeps one processor
  core busy until PP is closed, a later script is stopped by its time limit, or
  the page of a later one is left after more than six seconds.
- Once it is started, Python takes several hundred MB of memory, until PP is
  closed. It is not started if the sidebar shows no Python plugin.

## JavaScript plugins

- A plugin cannot write files. Its own files are all loaded, in alphabetical
  order, whether they are needed or not; they are no modules.
- A picture or a font in the folder of a plugin is not loaded. It can be
  written into a style sheet as a `data:` address.
- There is no timeout. A script that never ends keeps its page busy. On Linux
  PP stops it when the page is left, for which PP itself stands still for
  about two seconds; on the other systems this was not tried.
- The status shows when the plugin ran and how long the input took, but
  neither how long the script ran nor whether it failed.
- An error is shown with its file and line, but only as "Script error." if it
  happens in an element the plugin defines itself (`customElements.define`).
- The input is part of the page, so the page is at least as large as the
  input.
- There are no tests, and the repository has nothing to run a plugin without PP.

## Graphical elements and shared code

- The repository, the input and `plugins/shared/` each have a version, but only
  people can say whether a change needs a new one: `check.py` does not find a
  version that was not raised. If it is the one of the input, any plugin can
  then stop working; if it is the one of `plugins/shared/`, only a plugin that
  uses the folder.
- A plugin that uses `plugins/shared/` without saying so does not get the
  files. Its page then shows an error that names what is missing.
- The names, descriptions and texts of the plugins are English, whatever the
  language of PP, and so are the elements of the shared files. Numbers and dates
  are written with the separators and the order of PP's language; dates are
  always numeric, without names of months.
- The colors of gains and losses are those of PP, toned down; a browser too
  old for that (`oklch(from ...)` in a style sheet) shows them as PP does.
- A table is sorted with the mouse only. Text is put in the order of the
  language of the system, not of PP. Amounts are sorted by their number,
  whatever their currency, and a transfer into another currency by what was
  sent.
- The timeline has been tried with up to 10,000 entries. A table of that many
  transactions makes a page slow.
- A chart has eight colors: a pie or doughnut sums up further slices as
  "Other", and further lines or groups of bars are not drawn. Its axis of
  categories is not a time axis. Only a line chart can have a second axis of
  values. The part that was zoomed in to and the opacity of the details are not
  kept when the page is left.
- A band of a Sankey diagram leads from one column to the next only. The diagram
  cannot be zoomed in to, and how far it was scrolled is not kept when the page is left.
  Its order with the fewest turns is the best of those that were tried: there are too
  many to try them all, so a better one can exist.

## The plugins

What a single plugin does not cover is said in its own document, in the folder
`docs/` of the plugin. [README.md](README.md#the-plugins) lists them.

## Code that exists twice

- `fuzzy_search` has its own names of the types of transactions, beside
  those of `render.transaction_cells`.
- `pp-chart.js`, `pp-sankey.js`, `fuzzy_search` and
  `elements_gallery_javascript` write figures in the language of PP with a few lines
  of their own. The pages of the
  Python plugins use `plugins/shared/web/pp-fields.js` for this.
- `testfiles_pp/verify.py` and `testfiles_pp/writer/expectation.py` each have the
  few lines that write a number without zeros at its end.
- The code that refers to a transaction is made in Python
  (`calculate/references.py`) and in JavaScript (`calculate/references.js`).
- The table of `fuzzy_search` has the columns of `timeline` and
  **Source**, written a second time in JavaScript. Because it holds only a part
  of its rows, it also orders them itself when a heading is clicked, with a few
  lines that do what `pp-elements.js` does for other tables.
- The tests of `taxes_germany` make their securities, accounts and transactions
  themselves instead of with `plugins/shared/testing/builders.py`: they need
  several securities accounts with cash accounts of their own.
- The example of the loss pots is written down twice: as a story in
  `testfiles_pp/scenarios/loss_pots.py`, and in the tests of `taxes_germany`,
  because these run without `testfiles_pp/`. A test there compares both.
- `pp-chart.js`, `pp-timeline.js`, `pp-sankey.js` and `pp-period.js` each have the
  few lines that create an element with a class and a text.
- `box_spread` and `leverage_key_figures` connect their fields with their
  calculation in nearly the same way: `rendering/loan_cells.py` and `.js`, and
  `rendering/figure_cells.py` and `.js`. Both collect the cells of a row
  themselves, which `cells` of `pp-fields.js` does too.
- `private_property`, `rental_property` and `saving_sensitivity` are built alike. Their
  `rendering/cells.js`, `rendering/page.css` and `tests/page.js` are the same but
  for the names of the plugin and of its calculation; `cells.js` of `saving_sensitivity`
  also marks what is entered in its charts. `tests/support.py` and
  `rendering/cells.py` differ little, and the calculation scripts of both properties
  follow a loan period by period. A plugin never uses a file of another plugin.
- `progression`, `sankey_over_time` and `transaction_statistics` each have the few lines that
  put words into a text with names in braces, such as `{amount} on {day}`.
- The Python plugins whose page uses `pp-fields.js` each hand it the two
  separators of a figure with the same few lines. `render/elements.py` has them
  as well, for charts.

## Tests

- The Python code has unit tests, and so has the Java code of the plugin
  system. `python3 check.py` runs the first; the second run in a build of PP
  that is asked for them, see
  [patching-and-building.md](patching-and-building.md#unit-tests-of-the-java-code).
- Scripts inside a page returned by a Python plugin have no tests, also where
  they calculate, and the JavaScript plugins have none. The document of each
  plugin says what was compared or tried by hand instead. The exceptions are
  what `taxes_germany`, `nw_in_fiat_and_assets`, `progression`, `box_spread`,
  `leverage_key_figures`, `private_property`, `rental_property`,
  `saving_sensitivity`, `sankey_over_time` and `transaction_statistics` calculate in their pages, and what
  `box_spread`, `private_property`, `rental_property` and `saving_sensitivity` write into their cells:
  these tests need `node` or `gjs`, and `check.py` says how many were skipped without
  them.
- The scripts of the graphical elements (`plugins/shared/web/`) have none
  either. The exceptions are how `pp-fields.js` writes a figure,
  `pp-period-times.js`, which reads what is typed into the time filter,
  `pp-chart-range.js`, which finds the part of a chart that is shown after
  zooming in and the width of its bars, and `pp-sankey-layout.js` and
  `pp-sankey-order.js`, which find the places and the order in a Sankey diagram.
- What the test files do not check is said in
  [testfiles.md](testfiles.md#what-is-not-covered).

## Security

A plugin runs in a sandbox, see
[api/README.md](api/README.md#what-a-plugin-can-do). Unit tests
try about ninety ways out, from Python and from a page, and fail if one of
them works. What the sandbox does not cover, and what was not tried:

- It was tried on Linux only. The sandbox relies on the browser that is part
  of the system: WebKitGTK on Linux, WebKit on macOS, Edge WebView2 on Windows.
  On another system, open the two plugins **Forbidden Access** first. They
  try only the most important ways.
- An error in the browser itself can open a way out. An up-to-date system is
  part of the sandbox.
- What a plugin shows can be wrong: PP checks the form of a page, not what it
  says.
- A link can carry data to its server. PP shows the whole address and asks,
  and the user decides.
- A plugin can keep the computer busy, a Python plugin until its time limit.
- A file that a plugin has saved in `local/<name>/output/` is data, but
  another program can read more into it: a spreadsheet, for example, can
  take a cell of a `.csv` file for a formula.
- Outside of PP there is no sandbox: a script started by hand or by `check.py`
  has all rights of the user.
