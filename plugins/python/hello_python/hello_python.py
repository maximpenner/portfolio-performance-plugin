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
