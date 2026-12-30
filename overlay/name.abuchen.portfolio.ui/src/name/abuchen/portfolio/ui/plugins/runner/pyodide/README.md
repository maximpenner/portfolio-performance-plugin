# Pyodide

Third-party program, unchanged: Python, translated so that it runs inside a
browser. Runs every Python plugin, see `../PythonHost.java`.

| | |
|---|---|
| Version | 314.0.8, with Python 3.14.2 |
| Project | https://pyodide.org, https://github.com/pyodide/pyodide |
| Package | `pyodide-core-314.0.8.tar.bz2` of the release 314.0.8 on GitHub |
| Package checksum | sha256 `ff3e5f9d9bc8e98ff30b99515535fc24d375994f47a978c61975d653e162ca37` |
| License | MPL-2.0, see `LICENSE`; the Python in it: see `LICENSE.python` |

Files taken from the package:

| File here | sha256 |
|---|---|
| `pyodide.mjs` | `1bb8cc14f9405aaa7cd4e00c12edd0a8539de9cc026618d6ee5a9663f367dc70` |
| `pyodide.asm.mjs` | `22514b8be6980e28a02c8b1d6387ce8dfe666fc4edf8d547cff5dce29ff4d972` |
| `pyodide.asm.wasm` | `e14d49ceca9b4a0e274ea918f3a898de2d3880b6e5573a6cfe1a2267ecc70329` |
| `python_stdlib.zip` | `2bd3394a145bfbbe5bbc9d9d6ab9136abbb986c6fef6c142b3a2962227aa5c28` |

They hold Python and its standard library. `pyodide-lock.json` is shortened:
it keeps the part `info`, which Pyodide compares with its own version, and
lists no package. Packages would have to be downloaded, and a plugin has the
standard library only.

The two license texts are not in the package. `LICENSE` is the Mozilla Public
License 2.0, `LICENSE.python` the license that comes with every Python.

To update: download the new package, compare its checksum with the one of the
release, replace the four files, take over `info` in `pyodide-lock.json` and
update the tables. Then run the tests of the plugin system: `ScriptRunnerTest`
runs scripts and tries every known way out. Then open both plugins
**Forbidden Access** in Portfolio Performance.
