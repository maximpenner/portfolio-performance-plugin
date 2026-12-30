"""Stage 1: what is entered in the page, as objects.

The document from Portfolio Performance is parsed by the shared "parse". What
is left is the state of the plugin: the entries that Python calculates with.
``entries.js`` reads and changes the same state in the page.
"""

from .arrangements import Acquisition, Arrangements, file_key, read_arrangements

__all__ = ["Acquisition", "Arrangements", "file_key", "read_arrangements"]
