"""For the tests of the page: makes it, and finds its parts."""

import json
import re
from typing import Any, Dict, List, Tuple

import support  # noqa: F401 - sets the import path

from parse import Document

from calculating import calculate
from parsing import read_arrangements
from rendering import render_page

# a figure before the scripts of the page have written it
UNKNOWN = "\u2013"


def render(document: Document) -> str:
    return render_page(calculate(document, read_arrangements(document)), document.gui, document.file)


def content_of(html: str) -> str:
    """What is shown. The styles before it and the data and the scripts after it name the elements too."""
    return html[html.index("<body") : html.index('<script type="application/json" id="tax-data">')]


def data_of(html: str) -> Dict[str, Any]:
    """What the page hands to its scripts."""
    found = re.search(r'<script type="application/json" id="tax-data">(.*?)</script>', html, re.DOTALL)
    return json.loads(found.group(1))


def tab_of(html: str, label: str) -> str:
    """A tab, whether it stands under the name of a group or not."""
    start = re.search(r'<pp-tab label="%s"(?: group="[^"]*")?>' % re.escape(label), html).start()
    return html[start : html.index("</pp-tab>", start)]


def window_of(html: str, name: str) -> str:
    start = html.index('<div data-tax-window="%s">' % name)
    return html[start : html.index("</pp-dialog>", start)]


def table_after(html: str, text: str) -> str:
    """The first table behind this text."""
    start = html.index("<table", html.index(text))
    return html[start : html.index("</table>", start)]


def columns_of(table: str) -> List[str]:
    return re.findall(r"<th\b[^>]*>(.*?)</th>", table)


def lines_of(table: str, part: str = "tbody") -> List[List[str]]:
    """The content of each cell, with the elements in it."""
    body = re.search(r"<%s>(.*?)</%s>" % (part, part), table, re.DOTALL).group(1)
    lines = re.findall(r"<tr>(.*?)</tr>", body, re.DOTALL)
    return [re.findall(r"<td[^>]*>(.*?)</td>", line, re.DOTALL) for line in lines]


def figures_of(html: str) -> List[Tuple[str, str]]:
    """The places the scripts write a figure into, each with what it belongs to and its name, in their order."""
    return re.findall(r'data-tax-row="([^"]*)" data-tax="([^"]*)"', html)


def cells_of_tables(html: str) -> List[List[int]]:
    """For each table the number of cells in each of its lines, the one of the headings first."""
    found: List[List[int]] = []
    # a cell can hold a window with tables of its own
    open_ones: List[List[int]] = []
    for tag in re.findall(r"<(/?(?:table|tr|th|td))\b", html):
        if tag == "table":
            found.append([])
            open_ones.append(found[-1])
        elif tag == "/table":
            open_ones.pop()
        elif tag == "tr":
            open_ones[-1].append(0)
        elif tag in ("th", "td"):
            open_ones[-1][-1] += 1
    return found


def remark_field(line: str, *names: str) -> str:
    """The field beside this line, with a heading for its window. The script writes the remark into it."""
    heading = " \u00b7 ".join(["Remark", *names])
    field = '<textarea class="pp-input" rows="1" aria-label="%s" data-tax-remark="%s"></textarea>' % (heading, line)
    return '<pp-long-text heading="%s">%s</pp-long-text>' % (heading, field)


def text_of(html: str) -> str:
    """Only what can be read, as one line."""
    return re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", html)).strip()


def text_lines_of(table: str, part: str = "tbody") -> List[List[str]]:
    return [[text_of(cell) for cell in line] for line in lines_of(table, part)]


def sections_of(html: str) -> List[str]:
    """The sections that can be opened, each with all that is in it. Those inside of one are not listed."""
    found, depth, start = [], 0, 0
    for tag in re.finditer(r"<(/?)details\b[^>]*>", html):
        if tag.group(1):
            depth -= 1
            if depth == 0:
                found.append(html[start : tag.end()])
        else:
            start = tag.start() if depth == 0 else start
            depth += 1
    return found


def inside_of(section: str) -> str:
    """What a section shows when it is open."""
    return section[section.index("</summary>") + len("</summary>") : section.rindex("</details>")]


def summaries_of(html: str) -> List[str]:
    """The lines of the sections that can be opened."""
    return [text_of(summary) for summary in re.findall(r"<summary>(.*?)</summary>", html, re.DOTALL)]
