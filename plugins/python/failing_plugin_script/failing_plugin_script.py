#!/usr/bin/env python3
"""Plugin that fails on purpose.

Use it to check that Portfolio Performance survives a broken script: the page
of the plugin must show the exit code and the traceback below instead of a
result.
"""

import json
import sys


def main():
    data = json.loads(sys.stdin.read())
    count = len(data.get("transactions", []))

    # printed before the failure, so the error page shows partial output too
    print("<p>About to fail after reading %d transactions.</p>" % count)

    raise RuntimeError("This plugin fails on purpose (%d transactions were received)." % count)


if __name__ == "__main__":
    main()
