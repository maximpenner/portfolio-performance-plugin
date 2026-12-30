"""For the tests of a plugin that calculates in its page: runs the scripts of its ``calculating/`` outside of a page.

They use nothing of a browser, so ``node`` or ``gjs`` can run them; the latter
comes with GNOME. Without either such tests are skipped: ``needs_engine``.
"""

import json
import shutil
import subprocess
import unittest
from pathlib import Path
from typing import Any, List, Sequence

ENGINE = shutil.which("node") or shutil.which("gjs")

# put above a class of tests
needs_engine = unittest.skipUnless(ENGINE, "neither node nor gjs is installed")

_RUNNER = Path(__file__).resolve().parent / "run_scripts.js"


def run_scripts(scripts: Sequence[Path], calls: Sequence[Sequence[Any]]) -> List[Any]:
    """What each call returns.

    :param scripts: in the order in which the page loads them
    :param calls: each the object in ``window``, its function and the arguments
    """
    done = subprocess.run(
        [ENGINE, str(_RUNNER)] + [str(script) for script in scripts],
        input=json.dumps(calls).encode("utf-8"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if done.returncode != 0 or not done.stdout:
        raise AssertionError(done.stderr.decode("utf-8", errors="replace"))
    return json.loads(done.stdout.decode("utf-8"))
