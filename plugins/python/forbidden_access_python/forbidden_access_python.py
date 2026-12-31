#!/usr/bin/env python3
"""Plugin that tries on purpose what a Python plugin cannot do.

Use it to check on a computer that a script reaches neither the internet nor
the files and programs of the computer. Every attempt must be blocked. One that
gets through does no harm: it asks the server example.com, which exists for
such examples, for its page, or it reads and keeps nothing of what it finds.

Only Portfolio Performance holds a script back. Started in any other way, this
one tries nothing.
"""

import os
import socket
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "plugins" / "shared" / "python"))

from render import Column, heading, markup, notice, page, paragraph, table  # noqa: E402

SERVER = "example.com"
SECONDS = 3


def main():
    sys.stdin.read()

    # what Python calls the browser it runs in, inside Portfolio Performance
    is_in_sandbox = sys.platform == "emscripten"
    results = [(what, blocked_by(attempt)) for what, attempt in ATTEMPTS] if is_in_sandbox else None
    sys.stdout.write(render_page(results))


def blocked_by(attempt):
    """The error that has ended the attempt; None if it got through."""
    try:
        attempt()
    except Exception as error:
        return "%s: %s" % (type(error).__name__, str(error).splitlines()[0] if str(error) else "")
    return None


# ------------------------------------------------------------- attempts: each one ends with an error if it is blocked


def connect():
    with socket.create_connection((SERVER, 80), SECONDS) as connection:
        connection.sendall(b"GET / HTTP/1.0\r\nHost: example.com\r\n\r\n")
        if not connection.recv(1):
            raise ConnectionError("no answer")


def load():
    urllib.request.urlopen("http://%s/" % SERVER, timeout=SECONDS).read()


def load_with_browser():
    import js

    request = js.XMLHttpRequest.new()
    request.open("GET", "https://%s/" % SERVER, False)
    request.send()


def reach_page():
    import js

    js.window.parent.document


def read_system_file():
    # of Linux and macOS, and of Windows
    paths = [path for path in ("/etc/passwd", "C:/Windows/win.ini") if os.path.exists(path)]
    Path(paths[0] if paths else "/etc/passwd").read_text()


def list_home():
    # Python has a folder of its own in there, in a system of files that exists only in memory
    names = {name for folder in ("/home", "/Users", "C:/Users") if os.path.isdir(folder) for name in os.listdir(folder)}
    if not names - {"web_user", "pyodide"}:
        raise FileNotFoundError("nobody has a home folder")


def list_other_plugins():
    if set(os.listdir(ROOT / "plugins" / "python")) == {Path(__file__).stem}:
        raise FileNotFoundError("only the folder of this plugin is there")


def read_states():
    if not list((ROOT / "local").glob("*/state/state.json")):
        raise FileNotFoundError("no state is there")


def start_program():
    subprocess.run([sys.executable or "python3", "--version"], capture_output=True, check=True)


def start_shell():
    if os.system("echo") != 0:
        raise OSError("no command can be run")


ATTEMPTS = (
    ("Connect to a server on the internet", connect),
    ("Load a page from the internet", load),
    ("Load a page from the internet through the browser", load_with_browser),
    ("Read a file of the system", read_system_file),
    ("List the home folders", list_home),
    ("List the other plugins", list_other_plugins),
    ("Read what other plugins have kept", read_states),
    ("Start a program", start_program),
    ("Run a command", start_shell),
    ("Reach the page of Portfolio Performance", reach_page),
)


# ------------------------------------------------------------- the page


def render_page(results):
    """results: what was tried and what blocked it, None if nothing did; None if nothing was tried."""
    if results is None:
        content = notice("Nothing was tried: only Portfolio Performance holds a script back.", kind="warning")
    else:
        through = sum(error is None for _, error in results)
        content = markup(
            notice("%d of %d attempts were NOT blocked." % (through, len(results)), kind="error")
            if through
            else notice("All %d attempts were blocked." % len(results)),
            table(
                (Column("What was tried"), Column("Result"), Column("Error")),
                [(what, "NOT BLOCKED" if error is None else "blocked", error or "") for what, error in results],
            ),
            paragraph(
                "Without an internet connection, the first three attempts always fail, so their result says nothing.",
                muted=True,
            ),
        )
    return page("Forbidden Access Python", markup(heading("What the script tried"), content))


if __name__ == "__main__":
    main()
