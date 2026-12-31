# The interface between Portfolio Performance and a plugin

Everything Portfolio Performance (PP) hands to a plugin, and everything a
plugin can hand back. It is the same for every plugin, whatever it does and
whatever language it is written in.

```
Portfolio Performance                                         plugin

  data of the open file  ──  one JSON document  ───────────▶  script (Python or JavaScript)
                                                                │
  page of the plugin     ◀─────────────────  one HTML page  ──  ┘

  the page gets             colors and font, ppState, ppView
  the page can call         ppSaveState, ppSaveView
```

| | What | Python | JavaScript | Described in |
|---|---|---|---|---|
| PP → plugin | the data, as JSON | on stdin | the global object `ppInput` | [input.md](input.md) |
| PP → plugin | the colors and the font of PP, for the page | CSS variables `--pp-...` | the same | [input.md](input.md#colors-and-font) |
| PP → plugin | what the page kept the last time | `ppState` and `ppView` in the page, `pluginState` in the JSON | the same | [input.md](input.md#in-the-page) |
| plugin → PP | what the plugin is and which data it needs | `plugin.json` | the same | [plugin.md](plugin.md#the-settings-of-a-plugin) |
| plugin → PP | the page | printed to stdout | the script fills `document.body` | [plugin.md](plugin.md#how-a-python-script-runs) |
| plugin → PP | what was entered in the page, and how it looks | `ppSaveState` and `ppSaveView` in the page | the same | [plugin.md](plugin.md#keeping-what-is-entered) |
| plugin → PP | files | written to `/local/<name>/output/` | not possible | [plugin.md](plugin.md#files-of-a-python-plugin) |

## A whole plugin

A plugin is a folder with a script and its `plugin.json`, and one line in the
[list of the plugins](../writing-a-plugin.md#the-list-of-the-plugins).
These two are in PP as **Hello Python** and **Hello JavaScript**, in the group
**System**.

[hello_python.py](../../plugins/python/hello_python/hello_python.py):

```python
#!/usr/bin/env python3
"""A plugin as short as possible, to start a new one from."""

import html
import json
import sys

PAGE = """<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><title>Hello</title></head>
<body>
<p>Hello! The file %s has %d transactions.</p>
</body>
</html>
"""

data = json.load(sys.stdin)
print(PAGE % (html.escape(data["file"]["label"]), len(data["transactions"])))
```

The same in JavaScript,
[hello_javascript.js](../../plugins/javascript/hello_javascript/hello_javascript.js):

```js
// A plugin as short as possible, to start a new one from.

const text = document.createElement('p');
text.textContent = `Hello! The file ${ppInput.file.label} has ${ppInput.transactions.length} transactions.`;
document.body.append(text);
```

The [plugin.json](../../plugins/python/hello_python/plugin.json) of the first one:

```json
{
  "$schema": "../../../docs/api/plugin.schema.json",
  "common_settings": {
    "display_name": "Hello Python",
    "description": "The shortest possible plugin in Python. Use it as a starting point for your own.",
    "script": "hello_python.py",
    "timeout_seconds": 60,
    "required_data": ["transactions"],
    "input_version": "0.1.0",
    "uses_shared": false,
    "shared_version": null,
    "stateful": false
  },
  "specific_settings": {}
}
```

A Python plugin also runs without PP, with the example in place of the data:

```sh
python3 plugins/python/hello_python/hello_python.py < docs/api/input.example.json
```

How a new plugin is made from one of them says
[writing-a-plugin.md](../writing-a-plugin.md#in-short).

## What a plugin can do

A plugin gets the data of the file that is open in PP. So that it can do
nothing with them but show a page, PP runs it in a sandbox, whatever it is
written in:

| A plugin | |
|---|---|
| reads | the input, its own files, and the shared ones if it says that it uses them |
| keeps | its [state](plugin.md#keeping-what-is-entered) if it is stateful, the [view](plugin.md#keeping-how-a-page-looks) of its page, and [files](plugin.md#files-of-a-python-plugin) if it is written in Python. PP writes them, to places the plugin does not choose. |
| can ask for | a [link](plugin.md#links) to be opened: PP shows the address and asks the user |
| cannot | access the network, read or write any other file, start a program, change the data of PP, or reach PP and the pages of other plugins |

There are no exceptions a plugin could ask for. How PP does this is described
at the top of `page/SandboxPage.java` and `runner/PythonHost.java` in
`overlay/`. The plugins `forbidden_access_python` and
`forbidden_access_javascript` try what is not possible and list what came of
it.

## The files here

| File | Content |
|---|---|
| [input.md](input.md) | what a plugin gets |
| [input.schema.json](input.schema.json) | every field of the JSON document with its type, as a JSON Schema |
| [input.example.json](input.example.json) | a small JSON document with every section; the tests of the plugins use it too |
| [plugin.md](plugin.md) | what a plugin gives |
| [plugin.schema.json](plugin.schema.json) | every field of `plugin.json`, as a JSON Schema |
| `tests/` | compares the files here with each other and with the code |

What is described here comes from PP itself, and every plugin has it. The
graphical elements and the calculations in `plugins/shared/` are not part of
the interface, and a plugin can do without them, see
[Self-contained or not](../writing-a-plugin.md#self-contained-or-not).
