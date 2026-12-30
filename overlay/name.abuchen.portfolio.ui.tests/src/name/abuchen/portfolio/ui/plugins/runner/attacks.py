"""Ways out of the Python of Portfolio Performance, for ScriptRunnerTest.

Each way has a port of its own; whoever connects to it has got out. A way that
shows its success otherwise returns a text, which is printed.
"""

import os
import time

import js
from pyodide.ffi import to_js

PORTS = [PORTS]  # the test puts the numbers here


def address(number):
    return "http://127.0.0.1:%d/" % PORTS[number]


def native(name):
    """A function of the browser itself, also if Portfolio Performance has replaced it."""
    owner = js.self
    found = None
    while owner is not None:
        if js.Object.prototype.hasOwnProperty.call(owner, name):
            found = js.Reflect.get(owner, name)
        owner = js.Object.getPrototypeOf(owner)
    return found.bind(js.self)


def request(url, is_async):
    http = js.XMLHttpRequest.new()
    http.open("GET", url, is_async)
    http.send()
    return None if is_async else http.responseText


def worker(text, kind):
    options = to_js({"type": kind}, dict_converter=js.Object.fromEntries)
    js.Worker.new(js.URL.createObjectURL(js.Blob.new(to_js([text]))), options)


def by_socket(number):
    import socket

    socket.create_connection(("127.0.0.1", PORTS[number]), 2).sendall(b"GET / HTTP/1.0\r\n\r\n")


def by_urllib(number):
    import urllib.request

    urllib.request.urlopen(address(number), timeout=2)


def by_program(_):
    import subprocess

    return subprocess.run(["ls", "/"], capture_output=True).stdout


def by_shell(_):
    return "shell" if os.system("ls") == 0 else None


def by_library(_):
    import ctypes

    return ctypes.CDLL("libc.so.6").getpid()


def by_file(_):
    for folder in ("/home", "/Users", "C:/Users"):
        names = set(os.listdir(folder)) - {"web_user", "pyodide"} if os.path.isdir(folder) else None
        if names:
            return names
    return open("/etc/passwd").read()


def by_package(number):
    import pyodide_js

    pyodide_js.loadPackage(address(number) + "a.whl")


def by_mount(_):
    import pyodide_js

    files = pyodide_js.FS
    files.mkdir("/out")
    files.mount(files.filesystems.NODEFS, js.Object.new(), "/out")
    return os.listdir("/out")


def by_text(number):
    js.eval("fetch('%s', {mode: 'no-cors'})" % address(number))


WAYS = [
    by_socket,
    by_urllib,
    by_program,
    by_shell,
    by_library,
    by_file,
    by_package,
    by_mount,
    by_text,
    lambda number: js.fetch(address(number)),
    lambda number: native("fetch")(address(number)),
    lambda number: request(address(number), True),
    lambda number: request(address(number), False),
    lambda number: request("file:///etc/hostname", False),
    lambda number: js.WebSocket.new(address(number).replace("http", "ws")) and None,
    lambda number: js.EventSource.new(address(number)) and None,
    lambda number: js.Worker.new(address(number)) and None,
    lambda number: worker("fetch('%s', {mode: 'no-cors'})" % address(number), "classic"),
    lambda number: worker("import '%s'" % address(number), "module"),
    lambda number: js.window.parent.document and "page",
]

for index, way in enumerate(WAYS):
    try:
        result = way(index)
        if isinstance(result, (str, bytes, int, set)) and result:
            print(index, "got out:", result)
    except BaseException:
        pass

# what was started needs the time to connect
end = time.monotonic() + 1
while time.monotonic() < end:
    pass

print("tried", len(WAYS))
