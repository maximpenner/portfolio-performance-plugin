"""Runs the script of a plugin like a program: its input on stdin, its page on stdout.

This runs inside the Python of Portfolio Performance, before any plugin.
"""

import base64
import importlib
import io
import json
import os
import pkgutil
import runpy
import sys
import traceback

# what most plugins import: it is part of the memory every run starts with
import collections  # noqa: F401
import dataclasses  # noqa: F401
import datetime  # noqa: F401
import decimal  # noqa: F401
import enum  # noqa: F401
import html  # noqa: F401
import pathlib  # noqa: F401
import re  # noqa: F401
import typing  # noqa: F401


class _TooMuchOutput(BaseException):
    """Ends a script that prints more than Portfolio Performance shows."""


class _Limited(io.BytesIO):
    def __init__(self, limit):
        super().__init__()
        self._limit = limit

    def write(self, data):
        if self.tell() + len(data) > self._limit:
            raise _TooMuchOutput
        return super().write(data)


def prepare(modules):
    """Loads the shared modules while there is no script yet: that takes longer than most scripts.

    :param modules: the folder they are in
    """
    sys.dont_write_bytecode = True
    sys.path.insert(0, modules)
    try:
        for module in pkgutil.walk_packages([modules]):
            importlib.import_module(module.name)
    except BaseException:
        # a script that needs them loads them again, and its page shows the error
        _forget(modules)
    finally:
        sys.path.remove(modules)


def _loaded_from(modules):
    return [name for name, module in sys.modules.items()
            if (getattr(module, "__file__", None) or "").startswith(modules + "/")]


def _forget(modules):
    for name in _loaded_from(modules):
        del sys.modules[name]
    importlib.invalidate_caches()


def _is_in_the_way(modules, folder):
    """Whether a script in this folder has a module of its own with the name of a shared one."""
    own = {name.partition(".")[0] for name in os.listdir(folder)}
    return any(name.partition(".")[0] in own for name in _loaded_from(modules))


def run_plugin(script, text, modules, prepared, output, limit):
    """
    :param script: path of the entry script
    :param text: what the script finds on stdin
    :param modules: a folder in which it finds further modules; empty for none
    :param prepared: the folder whose modules were loaded by "prepare"; empty for none
    :param output: the folder whose files are handed over after the run
    :param limit: how many bytes the script may print, and may leave in the folder
    :return: JSON: how the run ended, what was printed, and the files, as base64
    """
    out, err = _Limited(limit), _Limited(limit)
    sys.stdin = io.TextIOWrapper(io.BytesIO(text.encode("utf-8")), encoding="utf-8")
    sys.stdout = io.TextIOWrapper(out, encoding="utf-8", write_through=True)
    sys.stderr = io.TextIOWrapper(err, encoding="utf-8", write_through=True)

    folder = os.path.dirname(script)
    if prepared and (not modules or _is_in_the_way(prepared, folder)):
        _forget(prepared)

    os.chdir(folder)
    sys.argv = [script]
    sys.path[:0] = [folder] + ([modules] if modules else [])
    sys.dont_write_bytecode = True

    end, code, files = "EXITED", 0, {}
    try:
        code = _run(script)
        files = _files(output, limit)
    except _TooMuchOutput:
        end = "TOO_MUCH_OUTPUT"

    return json.dumps({
        "end": end,
        "exitCode": code,
        "stdout": out.getvalue().decode("utf-8", "replace"),
        "stderr": err.getvalue().decode("utf-8", "replace"),
        "files": files,
    })


def _run(script):
    """The exit code of the script; what Python prints about an error goes to stderr."""
    try:
        runpy.run_path(script, run_name="__main__")
    except SystemExit as end:
        if end.code is None or isinstance(end.code, int):
            # True and False are numbers as well, but JSON would not write them as such
            return int(end.code or 0)
        print(end.code, file=sys.stderr)
        return 1
    except _TooMuchOutput:
        raise
    except BaseException as error:
        # without the lines of this file, which say nothing about the script
        trace = error.__traceback__
        while trace is not None and trace.tb_frame.f_code.co_filename != script:
            trace = trace.tb_next
        traceback.print_exception(type(error), error, trace)
        return 1
    return 0


def _files(folder, limit):
    """The files the script left in its folder, by their path in it, as base64."""
    found = {}
    for place, _, names in os.walk(folder):
        for name in names:
            path = os.path.join(place, name)
            limit -= os.path.getsize(path)
            if limit < 0:
                raise _TooMuchOutput
            with open(path, "rb") as file:
                found[os.path.relpath(path, folder)] = base64.b64encode(file.read()).decode("ascii")
    return found
