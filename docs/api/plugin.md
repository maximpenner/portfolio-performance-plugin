# What a plugin gives

What Portfolio Performance (PP) expects from a plugin, and how the plugin can
keep something in PP. What it gets is described in [input.md](input.md), the
overview of both is in [README.md](README.md).

| A plugin gives | How |
|---|---|
| its [settings](#the-settings-of-a-plugin) | the file `plugin.json` in its folder |
| a page | [Python](#how-a-python-script-runs) prints it, [JavaScript](#how-a-javascript-script-runs) fills it |
| what was [entered](#keeping-what-is-entered) in the page | `ppSaveState(text)`, called by the page |
| how the page [looks](#keeping-how-a-page-looks) | `ppSaveView(text)`, called by the page |
| [files](#files-of-a-python-plugin), only from Python | written to `/local/<name>/output/` |

## The settings of a plugin

What a plugin is and what it needs is in the file `plugin.json` of its folder:

```json
{
  "$schema": "../../../docs/api/plugin.schema.json",
  "common_settings": {
    "display_name": "Taxes Germany",
    "description": "Calculates the German taxes on your securities.",
    "script": "taxes_germany.py",
    "timeout_seconds": 60,
    "required_data": ["securities", "transactions"],
    "input_version": "0.1.0",
    "uses_shared": true,
    "shared_version": "0.1.0",
    "stateful": true
  },
  "specific_settings": {}
}
```

Both groups of settings, `common_settings` and `specific_settings`, must be
there, even if empty:

| Field | Meaning |
|---|---|
| `$schema` | where the [definition](plugin.schema.json) of this file is. An editor that knows JSON Schema, for example Visual Studio Code, then offers the fields and marks mistakes. PP does not read it. |
| `common_settings` | what every plugin has, see below |
| `specific_settings` | what only this plugin has, under names of its own choice; `{}` if there is nothing. PP does not hand them to the script; a Python script can read them from the `plugin.json` beside it. `save_input` does so: it saves only if its `save_to_file` is `true`. |

The common settings are the same fields for every plugin, in this order: what
the plugin is called, how it is run, and what it gets:

| Field | Meaning |
|---|---|
| `display_name` | what PP calls the plugin: in the sidebar, above its page and in the overview |
| `description` | shown in the overview and above the page of the plugin |
| `script` | the entry script, a file directly in the folder of the plugin. Its file ending, `.py` or `.js`, says which language it is written in. |
| `timeout_seconds` | how long a Python script may run, from 1 to 3600; usually 60. A JavaScript plugin has no time limit. |
| `required_data` | the data the plugin needs, named by the sections of the input, for example `["securities", "transactions"]`. PP builds only these, which is faster. `"all"` asks for all sections, `[]` for none. See [input.md](input.md#sections-on-request). |
| `input_version` | the version of the input the plugin was written for, for example `"0.1.0"`. PP leaves out a plugin that does not fit. See [The version of the input](input.md#the-version-of-the-input) |
| `uses_shared` | `true` if the plugin uses files of `plugins/shared/`, `false` if it is self-contained; see [Self-contained or not](../writing-a-plugin.md#self-contained-or-not) |
| `shared_version` | the version of `plugins/shared/` the plugin was written for, for example `"0.1.0"`; `null` if it is self-contained. See [The version of the shared files](../writing-a-plugin.md#the-version-of-the-shared-files) |
| `stateful` | `true` if the plugin keeps a state from one run to the next, `false` if not; see [Keeping what is entered](#keeping-what-is-entered) |

For a plugin of this repository, `check.py` wants `$schema` and every common
setting to be there, in this order, and the script to be named like the folder.
PP itself needs only `script` and `input_version`, and `shared_version` if the
plugin uses the shared files. For the others it has a default: the plugin is called like its
folder, the description is empty, it is stateless, self-contained, gets all
sections and may run for 60 seconds.

## How a Python script runs

A `.py` file is run like a program. The script

1. reads one JSON document from **stdin** (UTF-8),
2. prints an HTML page to **stdout** (UTF-8), starting with `<!DOCTYPE html>`
   or `<html>`,
3. exits with code 0.

The working directory is the folder of the script. The Python is
[Pyodide](https://pyodide.org), the usual Python 3.14 built to run inside a
browser. PP starts it in a hidden one of its own; a Python that is installed
on the computer is not used.

- The standard library is there, further packages are not. A plugin can bring
  one written in Python in its own folder.
- Not possible are threads, other programs and connections. `zoneinfo` knows
  no time zones. Missing are modules such as `tkinter`, `turtle`, `curses`,
  `dbm`, `idlelib`, `venv` and `ensurepip`.
- Every run starts anew: nothing of an earlier run or of another plugin is
  left.
- Python is started in the background when the first file is opened. A run
  waits for it only within the first seconds, and after a script was stopped;
  see [limitations.md](../limitations.md#python-plugins).

The run counts as failed, and PP shows an error page with the reason, if the
script

- exits with a non-zero code, as after an exception that is not caught,
- prints nothing to stdout,
- takes longer than 60 seconds, or than the time its `plugin.json` gives it (it
  is stopped),
- prints more than 64 MB (it is stopped),
- cannot be started,
- prints something that is not a valid HTML page, or
- leaves files that PP cannot save, see
  [Files of a Python plugin](#files-of-a-python-plugin).

Below the reason, the error page shows what the script wrote to stderr and
stdout. Of a script that took too long or could not be started PP has neither,
and if its files cannot be saved, the page shows stderr only.

PP checks the page with an HTML parser before showing it. A browser would show
a broken page anyway and guess what was meant; PP lists the problems with line
and column instead, for example an end tag without a start tag or a quote that
is never closed. End tags that HTML allows to leave out, such as `</p>` or
`</td>`, are no problem.

For PP, a `#!` line and the executable bit of a `.py` file do not matter. The
entry scripts of this repository have both, so that they can also be started directly,
outside of PP.

## How a JavaScript script runs

A `.js` file is not started as a program. PP puts it into the page it shows,
and the browser that is part of PP runs it there.

- The input is the global object `ppInput`.
- The body of the page is empty; the script fills it.
- The other `.js` and `.css` files in the folder of the plugin are already
  loaded, in the order described in
  [writing-a-plugin.md](../writing-a-plugin.md#javascript).
- So are the graphical elements of `plugins/shared/web/` and the code in
  `plugins/shared/javascript/`, but only if its `plugin.json` says that the
  plugin uses them (`"uses_shared": true`).
- If the script throws an error, the page shows the message, the file and the
  line.

## What does not work in a page

A page is shown in a frame that may run scripts and nothing else. This holds
for the page of a JavaScript plugin and for one that a Python script returns:

- Styles, scripts, pictures and fonts are written in the page itself, the last
  two as `data:` addresses. Nothing is loaded.
- `<link>`, `<iframe>`, `<frame>`, `<object>` and `<embed>` do not exist. In the
  HTML of a page they are shown as text, and a script that makes one gets an
  error.
- A script cannot make a `<script>` either. For data that belongs to an
  element it uses `<template type="application/json">`.
- A `<script>` in the HTML may have the attributes `type`, `id`, `class` and
  `data-...` (letters and hyphens only), each value in double quotes and without
  `<`, `>` and `&`. One that is written in any other way does not run.
- An attribute with code (`onclick="..."`) and an address with code
  (`javascript:`) do not run: use `addEventListener`.
- `alert`, `confirm` and `prompt`, new windows, downloads and sending a form
  do nothing. `<pp-dialog>` shows a window inside the page.
- `localStorage` and cookies do not exist. What is to stay goes into the
  [state](#keeping-what-is-entered).
- A text is put on the clipboard with `document.execCommand('copy')`, after a
  click. `ppRender.copyText` and `copy_text` do it.

A name that starts with `pp` (a global object, a CSS variable `--pp-`, an
element `<pp-...>`) belongs to PP and to `plugins/shared/`. A new plugin
should use other names, so that a later addition does not collide with it.

## Links

A link in the page to a web page or a mail address (`http://`, `https://`,
`mailto:`) is opened by the system, in its browser or mail program, after PP
has shown the address and asked: an address can carry data to its server. In
that question "No" is selected, because a page can ask without a click.
After a "No", the links of the page do nothing until it is opened again, and
an address of more than 1,000 characters is never opened. The page of the
plugin stays as it is.

## Keeping what is entered

A plugin runs anew every time its page is opened. What the user typed into a
page would be lost; for a plugin that its `plugin.json` calls stateful
(`"stateful": true`), PP therefore keeps one JSON value, its state:

```js
// what the page of this plugin kept last time; null if nothing yet
const state = window.ppState || {};

state.limit = 1000;
if (window.ppSaveState) {
    window.ppSaveState(JSON.stringify(state));
}
```

PP sets `window.ppState` in the head of every page of the plugin, before any
script of the page runs. `ppSaveState` keeps the JSON text it is given in place
of the value before and returns `true`; for text that is no JSON or longer than
about one million characters (1,048,576) it returns `false` and nothing
changes. What is `null` in an object is left out, with its key. PP counts the signs `<`, `>`, `&`, `=` and `'` as six signs each,
because it writes them that way into a page. If the value is too long that way,
or PP cannot write it to the disk, the status above the page says so. Both work
the same for a page returned by a Python script and for a JavaScript plugin.
Outside PP, and for a stateless plugin, both are missing, so check for them.

Keep a field while it is typed in (the event `input`), not only when it is
left (the event `change`). A page is often left by a click in the sidebar of
PP, with the cursor still in the field: the field is then never told that the
typing is done, and what was typed would be lost. `ppFields` of
`plugins/shared/web/pp-fields.js` does so for its fields.

The script gets the kept value as well: it is `pluginState` in the input, as
it was when the plugin started, and `document.plugin_state` in the Python
library. A script can therefore calculate with what was entered. The key is
missing as long as nothing was kept.

The value is stored as `local/<name>/state/state.json`, with the name of the
plugin, and Git ignores it. It has line breaks and indentation, unless they
would make it too long. It is one value for all files opened in PP: a plugin
whose entries belong to a file keys them by `file.path` of the input, as
`taxes_germany` does.

A plugin can be open for two files at once, and each page knows the state as it
was when the page was made. PP therefore does not replace the kept value with
the one a page hands over, but makes the changes of this page in it: objects
are compared key by key, everything else, a list for example, is one value. If
both pages change the same value, the last change counts. A page does not see
what the other one has kept until it is opened again.

A state can stop fitting the file it was entered for, and a plugin can then
fail on it. The page of a stateful plugin therefore has the button **Reset
state**: it deletes the file, after a question that names it, and runs the
plugin again. **Show state** beside it shows the file.

## Keeping how a page looks

Because a plugin runs anew every time its page is opened, the page would
always start the way it is written: on its first tab, with its sections
closed and its tables unsorted. PP therefore keeps the view of a page, for
every plugin, stateful or not:

- the tab that is shown (`<pp-tabs>`),
- the sections and details that are open (`<details>`),
- the column and the direction a table is sorted by (`pp-sortable`).

A plugin does nothing for this. The script of the graphical elements,
`plugins/shared/web/pp-elements.js`, reports every change and puts the page
back when it is opened again. It gets the view as `window.ppView`, which PP
sets in the head of the page like `ppState`, and reports it with the function
`ppSaveView`, which takes a JSON text of at most 102,400 characters. A page
should not use these two names for something of its own. A self-contained
plugin has no such script: its page starts as it is written, unless it uses
the two itself in the same way.

The view is kept in the memory of PP, for each open file and plugin, as long
as the file stays open. It is never written to a file: after the file or PP
is closed it is gone. **Reset state** deletes it too.

An element is known by its place among the elements of its kind in the page.
If the page has other elements the next time, because the data has changed,
what no longer fits is left out. What is typed into a field, the position of
a timeline, the part of a chart that was zoomed in to, the opacity of its details
and how far the page was scrolled are not part of the view.

## Files of a Python plugin

The script sees copies of its files in a small world of its own, in the same
places as in the repository:

| Path | Content |
|---|---|
| `/plugins/python/<name>/` | the folder of the plugin, also for one in `local/plugins/`. Left out are the folder `tests/`, every folder `__pycache__/`, everything whose name starts with a dot, and links. |
| `/plugins/shared/python/`, `/plugins/shared/web/` | the shared files, if the plugin uses them |
| `/local/<name>/output/` | does not exist at the start of a run: a script that leaves files makes it first |

If the plugin uses the shared files, all modules in `/plugins/shared/python/`
are loaded before the script starts, whether it imports them or not: the
import in the script then takes no time. A module of the plugin with the same
name as a shared one still goes first. The time in the status is that of the
script alone.

It can write wherever it wants, but what it writes is gone after the run,
except for the files in the last folder: PP saves them to
`local/<name>/output/`, and the status above the page says so. A file of the
same name is replaced, others stay.

- The files are directly in the folder. Their names start with a letter, a
  digit or `_`, consist of letters, digits, spaces and `_ - .`, at most 100 of
  them before the ending, and end with `.csv`, `.json`, `.md`, `.png` or
  `.txt`, in lower case. A name that Windows keeps for a device, such as
  `con.txt` or `nul.csv`, is not allowed.
- There are at most 100 of them, with 64 MB together.
- They are saved only if the run did not fail. If one of them is not allowed,
  none is saved.

`plugins/python/save_input/` does this, but only if the user has set
`save_to_file` to `true` in its `plugin.json`.
