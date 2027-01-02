# Using plugins in Portfolio Performance

What the patched Portfolio Performance (PP) looks like and how a plugin is run.

## The Plugins entry

The sidebar has a section **Plugins**, between **Taxonomies** and **General
Data**. Below it are the groups of `plugins/plugins.json`, and below each
group, indented, its plugins: one entry per plugin, in the order of that
list. A plugin that is not checked in the overview is not shown, and neither
is a group without a checked plugin.

```
Plugins
  System
    Show Input
    Save Input
    ...
    Hello Python
    Hello JavaScript
  Securities
    Sankey over Time
    Price Check
  Transactions
    Timeline
    Statistics
    Fuzzy Search
    Change Log
    Sanity Check
  Net Worth
    Progression
    NW in Fiat and Assets
  Taxes
    Taxes Germany
  Leveraging
    Leverage Key Figures
    Box Spread
  Real Estate
    Private Property
    Rental Property
  Fail Tests
    Failing Plugin Script
    Failing Plugin HTML
    Forbidden Access Python
    Forbidden Access JavaScript
```

A click on a group shows its page: the name of the group and what its plugins
are about, as written in the list. A click on **Plugins** itself shows the
overview. Its first line says how many groups and plugins the list has, how many
plugins are in the sidebar, and when the list was read. Then come
[the two folders](#the-two-folders), and below them three tabs,
which look and work like those of the plugins: the overview is made with the
same [graphical elements](../plugins/shared/web/README.md). If PP cannot read
them, the three parts are shown one below the other.

**Build** names the versions that work together: of PP, of the plugin system,
which is [this repository as a whole](patching-and-building.md#the-version-of-the-repository),
and below it, as parts of the plugin system, of the
[input for plugins](api/input.md#the-version-of-the-input) and of the shared library, the
[shared files](writing-a-plugin.md#the-version-of-the-shared-files). For PP and
the plugin system it also names the commit with its date and time; a click on
the commit opens its page in the browser, after a question. Both are named
[as `apply.sh` found them](patching-and-building.md#which-version-pp-was-built-with)
when it patched PP. The plugins and the shared library are read from their folder
and can be newer.

**Add/Remove** lists the plugins and adds them to the sidebar or removes them
from it:

- **In sidebar**, at the right of each plugin: a checkbox. Only a plugin that
  is checked appears in the sidebar. PP keeps the choice in
  `local/sidebar.json`, reads the list again and updates the sidebar at
  once; it does not have to be restarted.
- a table of all plugins, group by group: name and description, as written in its
  `plugin.json`, the language of its script, the input the plugin asks for, the
  time limit of a Python plugin if it is not 60 seconds, and whether the plugin
  is stateful or stateless. The input is written as in `plugin.json`: the names of the
  [sections](api/input.md#sections-on-request) or `all`, and nothing if it asks
  for none. A plugin whose script does not exist is marked.
- where the list is (`plugins.json` with its full path), and the one of the
  plugins in `local/plugins/`, if there are any,
- the groups and plugins of the list that PP cannot use, each with its number
  in the list and the reason, for example a second plugin of the same name, or
  one that was written for another version of the
  [input](api/input.md#the-version-of-the-input) or of the
  [shared files](writing-a-plugin.md#the-version-of-the-shared-files).
  They are left out of the sidebar. As long as there is such a problem, the
  overview opens on this tab; otherwise it opens on **Build** at first, and
  later on the tab on which it was left.

**Workspace** shows the [workspace folder](#the-two-folders), at first
[`local/`](writing-a-plugin.md#the-folder-local), which holds your own data: where it is, what it can contain, and what is in it.

The files are listed as a tree, whose folders can be closed. For each file it
shows the name, the size and the time of the last change, never what is in the
file. The tree is brought up to date after a click on a checkbox and whenever
you come back to the window of PP.

- Up to 1,000 folders and files are listed. If there are more, the tab says so.
- A link is shown as a file and not followed.
- Of a folder in which `check.py` tests a plugin (`check-...`) only the name is
  shown, with the words "test content, not listed".

The folder has nothing to do with the folder that PP itself calls its workspace.

### The two folders

Above the tabs are two folders, each with what it is for and a button to choose
another one, at any time:

| Folder | Holds | PP |
|---|---|---|
| **Plugin folder** | the plugins, in its `plugins/` | only reads it |
| **Workspace folder** | your own data: what you enter in the plugins, files they save, your choice for the sidebar, and plugins you have added yourself | writes to it |

At first the plugin folder is the one
[PP was built with](patching-and-building.md#where-pp-finds-the-plugins), and the
workspace folder is `local/` in it. They can be in different places.

If the plugin folder does not exist, for example because PP was copied to another
computer, there are no plugins in the sidebar, and the page behind **Plugins**
says which file is missing.

- **Change plugin folder...**: choose the folder that contains `plugins/`, such
  as `portfolio-performance-plugin`. One without `plugins/plugins.json` is
  refused. The workspace folder stays what it is; only if it does not exist and
  was never chosen, it becomes `local/` in the new plugin folder.
- **Change workspace folder...**: choose any folder PP can write to, also an
  empty one, but none that holds the plugins. Nothing is copied: what you entered
  stays in the folder used before, and is there again when you go back to it. To
  take it along, copy the content of the folder before you choose the copy.
- PP reads everything again at once, for all open files, and does not have to
  be restarted. A plugin whose page is open in another file stays there, and
  keeps its entries in the folder used before, until the page is left.
- PP remembers both folders for the next start.

After `plugins.json` or a `plugin.json` was changed, for example for a new
plugin, close the file in PP and open it again. A click on any checkbox reads
the list again too.

`plugins/plugins.json`, and `local/plugins/plugins.json` for plugins that Git
ignores, are the only places that say which plugins
exist. PP does not search the folders, and a script cannot be picked by hand.
See [writing-a-plugin.md](writing-a-plugin.md#plugins-that-git-ignores).

## A plugin page

A click on a plugin runs it and shows its page. From top to bottom:

1. the name of the plugin (`display_name` in its `plugin.json`),
2. its description from `plugin.json`,
3. the status: when it ran, how long PP needed to build the input and how long
   the script took, or that it failed, and where files were saved if the
   plugin has written some,
4. only for a stateful plugin: the buttons **Show state** and **Reset state**,
   see below,
5. a horizontal line, and below it what the plugin has rendered.

- The plugin runs every time its page is opened, with the data as it is then.
  There is no button for it: to run it again, open the page again.
- The script is read from disk on every run, so a changed script takes effect
  the next time the page is opened.
- Leaving the page while a script is still running stops the script.
- Coming back to a page shows it as it was left: the same tab, the same
  sections open, the tables sorted as before. PP keeps this for each open
  file as long as the file stays open, in memory only: nothing is written,
  and after closing the file or PP the page starts as it is written again.
- A table in the order of dates has the latest on top, unless its order says
  something else.
- Nothing has to be installed for a plugin: PP brings the Python for the
  Python plugins, and its browser runs the JavaScript plugins. A Python plugin
  that is opened within the first seconds after the start of PP takes a moment
  longer.
- The page has the background, text color and font of PP, in the light and in
  the dark theme.
- Ctrl+A selects the content of the field that is in use, otherwise the whole
  page.
- Dragging with the left mouse button zooms in to a part of a line or bar chart,
  dragging with the middle one moves this part to the left or the right, and a
  right click shows all of the chart again. The slider below a chart fades the
  details that hovering shows; at 0 % they are not visible.
- A link to a web page opens in the browser of the system, not inside PP. PP
  shows the address and asks before: an address can carry data to its server.

## Stateful plugins

A plugin is stateful or stateless, as its `plugin.json` says. A stateful plugin
keeps what is entered in its page and shows it again the next time. It can be
open for several files at once: what is entered in each page is kept, and a page
shows what was entered in another one when it is opened again.

**Show state** opens a window with everything the plugin has kept, for every
file, as JSON: the content of `local/<name>/state/state.json` as it is at this
moment. It cannot be changed there. If nothing was kept yet, PP says so.

**Reset state** deletes everything the plugin has kept, for every file, and
runs the plugin again. Its page then also starts as it is written: on its
first tab, with its sections closed. PP asks before it deletes, and the
question names the file: `local/<name>/state/state.json` with its full path.
Your portfolio files are not changed. Use it if a plugin no longer works after
the file was changed, or to start over.

## If a script fails

A Python script can fail in two ways. PP shows an error page in both cases,
and the status above the line says "Failed".

| What went wrong | What PP shows | Plugin to try it |
| --- | --- | --- |
| The run failed: the script exits with a non-zero code, prints nothing, takes longer than its time limit (60 seconds unless its `plugin.json` says otherwise), prints more than 64 MB, writes files PP cannot save or cannot be started. | The reason, and what the script wrote to stderr and stdout. After the time limit, or if it cannot be started, there is only the reason; if its files cannot be saved, stderr only. | `failing_plugin_script` |
| The run worked, but what the script printed is not a valid HTML page. | The problems in the HTML with line and column, and what the script printed. The broken page itself is not shown. | `failing_plugin_html` |

An error page shows at most the first 10,000 characters of an output.

If PP itself fails to build the input, the script is not run at all, and the
error page says so. That is an error of the plugin system, not of the script.
If only one section fails, for example because something is changed in the file
at the same moment, the plugins of this repository that read it stop and name
it: a page that shows too little would look like a right one. Open the plugin
again.

A plugin that uses several GB of memory is ended by the browser it runs in, or
by the system. PP works on as before. On Linux it says so in place of the page;
elsewhere it does not notice, see [limitations.md](limitations.md).

A JavaScript plugin that fails shows a box at the top of its page, with the
error message, the file and the line. What the script built before the
error stays visible below. The status above the line still shows a normal
run, because PP does not learn about errors inside the page.

## Security

A plugin gets the data of the open file, so PP runs it in a sandbox: it shows
its page and can do nothing else. It cannot access the network, read or write
other files, start programs or change the portfolio file. What it keeps is
saved by PP, in the folder `local/<name>/`. The plugins **Forbidden Access
Python** and **Forbidden Access JavaScript** try what is not allowed and list
what was blocked: open them once on a computer to see that the sandbox holds
there.

This was tried on Linux only. What the sandbox does not cover is said in
[limitations.md](limitations.md#security), and what it means for a plugin in
[api/README.md](api/README.md#what-a-plugin-can-do).

See also the [list of the documents](README.md) for what each plugin does.
