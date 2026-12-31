"""The page as a whole, and what its scripts need to find in it.

The tabs with fields have tests of their own.
"""

import json
import re
import unittest
from dataclasses import replace

from example import example
from page_parts import cells_of_tables, content_of, data_of, figures_of, render, summaries_of, tab_of, text_of
from support import PLUGIN, load_document, without_base_rates

from calculating.payments import Obstacle
from parse import Format
from rendering import labels
from rendering.figures import events_id, pots_id
from rendering.page import CALCULATION, RENDERING

TABS = ["Instructions", "Security Type", "Location", "Tax Rate", "Loss Pots", "Vorabpauschale", "Tax Payments"]
TABS += ["Tranches", "Sale Optimizer", "Checks"]


def source_of(name: str) -> str:
    """A script without its comments."""
    text = (PLUGIN / name).read_text(encoding="utf-8")
    return re.sub(r"/\*.*?\*/|^\s*//[^\n]*$", "", text, flags=re.DOTALL | re.MULTILINE)


def texts_in(value):
    """Every text in it, whatever it is a part of."""
    if isinstance(value, str):
        return [value]
    parts = value.values() if isinstance(value, dict) else value
    return [text for part in parts for text in texts_in(part)]


def in_german(document):
    return replace(document, gui=replace(document.gui, format=Format(",", ".", "dd.MM.yyyy")))


class PageTest(unittest.TestCase):
    def test_every_word_is_english_except_for_the_vorabpauschale(self):
        texts = " ".join(texts_in([value for name, value in vars(labels).items() if name.isupper()]))
        self.assertIn("Vorabpauschale", texts)

        german = "verlust|aktie|sonstige|freistell|abgelt|steuer|bescheinig|zins|pauschalen|gewinn|gesetz|stg"
        self.assertEqual(re.findall(r"\w*(?:%s)\w*" % german, texts, re.IGNORECASE), [])
        self.assertEqual({letter for letter in texts if letter.isalpha() and not letter.isascii()}, set())

    def test_has_its_tabs(self):
        html = render(example())

        self.assertTrue(html.startswith("<!DOCTYPE html>"))
        self.assertEqual(re.findall(r'<pp-tab label="([^"]*)"', content_of(html)), TABS)

    def test_the_name_of_a_security_is_escaped(self):
        # the sample has "<AG>" in it
        html = render(load_document())
        self.assertNotIn("<AG>", html)
        self.assertIn("Example &lt;AG&gt;", content_of(html))

    def test_a_bank_in_a_year_has_one_remark_in_both_tabs(self):
        """The fields of both tabs have the name of the same line; everything else has a field in one of them."""
        html = render(example())
        lines = [re.findall(r'data-tax-remark="([^"]*)"', tab_of(html, name)) for name in TABS]

        obligations, payments = (lines[TABS.index(name)] for name in ("Vorabpauschale", "Tax Payments"))
        self.assertEqual(set(obligations) & set(payments), {"2023/P", "2024/P", "2024/Q", "2025/P", "2025/Q"})
        # the only sale, and all of its bank in this year
        self.assertLessEqual({"events/2025/Q", "sale"}, set(payments))
        self.assertEqual(sum(len(found) for found in lines), len(obligations) + len(payments))
        for found in (obligations, payments):
            self.assertEqual(len(found), len(set(found)))

    def test_the_securities_accounts_are_listed_by_name_in_every_tab(self):
        file = example()
        names = ["Depot P", "Depot Q"]
        # not the order of the file
        file = replace(file, portfolios=file.portfolios[::-1])
        self.assertEqual([portfolio.name for portfolio in file.portfolios], names[::-1])
        html = render(file)
        # what the scripts list
        self.assertEqual([one for one in data_of(html)["accountOrder"] if one in "PQ"], ["P", "Q"])

        for name in ("Location", "Loss Pots", "Vorabpauschale", "Tax Payments", "Tranches", "Sale Optimizer"):
            tab = tab_of(html, name)
            # in the line of a year both, one behind the other
            shown = re.findall(r">(Depot [PQ])<", re.sub(r"<summary>(Depot [PQ])", r"<summary>\1<", tab))
            self.assertEqual(list(dict.fromkeys(shown)), names, name)

    def test_everything_is_closed_at_first(self):
        sections = re.findall(r"<details[^>]*>", content_of(render(example())))
        self.assertGreater(len(sections), 5)
        self.assertEqual({section for section in sections if re.search(r"\bopen\b", section)}, set())

    def test_what_a_script_shows_is_hidden_until_then(self):
        content = content_of(render(example()))

        for hidden in (
            r'data-tax-notice="not-kept" hidden>Portfolio Performance could not save',
            r'data-tax-notice="attention" hidden>',
            r'data-tax-notice="open-again" hidden>',
            r'<div data-tax-part="occasions" hidden>',
            r'data-tax-part="no-occasions" hidden>',
            r'<div data-tax-part="sales" hidden>',
            r'data-tax-part="no-sales" hidden>',
            r'<div data-tax-part="payments" hidden>',
            r'data-tax-part="no-payments" hidden>',
            r'<div data-tax-part="suggestions" hidden>',
            r'<div data-tax-part="findings" hidden>',
            r'data-tax-part="no-findings" hidden>',
            r'data-tax-part="forget" hidden>',
            r'<div hidden><div data-tax-window="tranche">',
        ):
            self.assertIn(hidden, content)

    def test_every_line_of_a_table_has_a_cell_for_each_column(self):
        for document in (example(), load_document()):
            tables = cells_of_tables(content_of(render(document)))
            self.assertGreater(len(tables), 20)
            for lines in tables:
                self.assertEqual(set(lines), {lines[0]}, lines)

    def test_every_column_of_figures_is_written_to_the_right(self):
        words = {"", "Acquired", "Date", "Security", "Securities account", "Transaction", "Type", "Status", "Year"}
        words |= {"Base rate and actual gain of", "Base rate of", "Virtual gain in", "Virtual gain on"}
        words |= {"Tax is paid in", "Bank abroad: tax is paid in", "Bank in Germany: tax is paid in"}
        words |= {"Tax return for", "Location", "Remark", "Reference"}
        words |= {"Step", "With the figures", "Check", "Finding", "About", "More"}
        words |= {"Bought on", "Booked for", "Held at its end in", "Paid from (EUR)", "The shares"}
        words |= {"Payment", "Was for"}
        # fields in one table and figures in another one, or the words of one
        either = {"Amount (EUR)", "Change in %"}

        for document in (example(), load_document()):
            headings = re.findall(r"<th( class=\"pp-number\")?>([^<]*)</th>", content_of(render(document)))
            self.assertGreater(len(headings), 100)
            for is_number, name in headings:
                if name not in either:
                    self.assertEqual(bool(is_number), name not in words, name)

    def test_introductions_are_gray(self):
        content = content_of(render(example()))
        others = content.replace(tab_of(content, "Instructions"), "")

        plain = [text for style, text in re.findall(r"<p( class=\"pp-muted\")?>(.*?)</p>", others) if not style]
        # only what holds a button
        self.assertEqual([text for text in plain if not text.startswith("<button")], [])

    def test_follows_the_language_of_portfolio_performance(self):
        html = render(in_german(example()))

        self.assertIn("Last price 140,00 EUR on 20.05.2025", html)
        self.assertIn('value="26,375" class="pp-input pp-number" id="tax-rate"', html)
        self.assertIn('placeholder="0,00"', html)
        self.assertEqual(data_of(html)["format"], {"decimalSeparator": ",", "groupingSeparator": "."})

    def test_a_file_without_transactions(self):
        html = render(replace(load_document(), transactions=()))

        for name in TABS[1:-1]:
            self.assertEqual(text_of(tab_of(html, name)), "The file has no transactions with securities.")
        # only the windows have fields: nothing opens them
        self.assertNotIn("<input", content_of(html).split("<div hidden><div data-tax-window")[0])
        # the instructions are there
        self.assertEqual(summaries_of(html), summaries_of(tab_of(html, "Instructions")))

        data = data_of(html)
        for name in ("rows", "payments", "positions", "sales", "income", "arrivals", "departures"):
            self.assertEqual(data[name], [])


class ScriptsTest(unittest.TestCase):
    """The scripts find their places by name: a name that is spelled otherwise on one side would do nothing."""

    def setUp(self):
        self.sources = {name: source_of(name) for name in CALCULATION + RENDERING}
        self.shown = "".join(source for name, source in self.sources.items() if name.startswith("rendering/"))
        self.content = content_of(render(example()))

    def test_every_script_of_the_plugin_is_in_the_page(self):
        files = {path.relative_to(PLUGIN).as_posix() for path in PLUGIN.rglob("*.js")}
        self.assertEqual(set(self.sources), {name for name in files if not name.startswith("tests/")})

    def test_what_calculates_knows_nothing_of_the_page(self):
        for name in CALCULATION:
            self.assertFalse(name.startswith("rendering/"), name)
            self.assertNotRegex(self.sources[name], r"\bdocument\b|ppTaxPage|ppFields", name)
        for name in RENDERING:
            self.assertTrue(name.startswith("rendering/"), name)

    def test_each_uses_only_what_the_ones_before_it_left(self):
        known = set()
        for name, source in self.sources.items():
            known |= set(re.findall(r"window\.(ppTax\w+) = ", source))
            self.assertEqual(set(re.findall(r"window\.(ppTax\w+)", source)) - known, set(), name)

    def test_what_one_takes_from_another_is_handed_out_there(self):
        handed_out, taken = set(), set()
        for source in self.sources.values():
            made = re.search(r"^window\.(ppTax\w+) = .*?^    return \{(.*?)\};\n\}", source, re.DOTALL | re.MULTILINE)
            if made:
                handed_out |= {"%s.%s" % (made.group(1), part) for part in re.findall(r"(\w+): ", made.group(2))}

            # by its whole name, or by a short one; the entries are passed on under theirs
            taken |= set(re.findall(r"window\.(ppTax\w+\.\w+)", source))
            taken |= {"ppTaxEntries." + part for part in re.findall(r"\bentries\.(\w+)", source)}
            for short, whole in re.findall(r"const (\w+) = window\.(ppTax\w+);", source):
                parts = re.findall(r"(?<!\w)(?<!\w\.)%s\.(\w+)" % short, source)
                taken |= {"%s.%s" % (whole, part) for part in parts}

        # two lists are called entries as well
        taken -= {"ppTaxEntries.forEach", "ppTaxEntries.reduce"}
        self.assertGreater(len(taken), 50)
        self.assertEqual(taken - handed_out, set())
        # and nothing is handed out that nobody takes; these two are for the tests
        self.assertEqual(handed_out - taken, {"ppTaxLossPots.yearOf", "ppTaxAssignment.split"})

    def test_they_stand_in_the_page_in_their_order(self):
        html = render(example())
        names = [re.search(r"window\.(ppTax\w+) = ", source) for source in self.sources.values()]
        places = [html.index(found.group(0)) for found in names if found]

        self.assertGreater(len(places), 10)
        self.assertEqual(places, sorted(places))
        # the data they read is there before them, and so is what they share with other plugins
        self.assertLess(html.index('id="tax-data"'), places[0])
        self.assertLess(html.index("window.ppFields = "), places[0])

    def test_what_they_look_for_is_in_the_page(self):
        attributes = set(re.findall(r"\[(data-[\w-]+)", self.shown))
        attributes |= set(re.findall(r"byId\('(data-[\w-]+)'\)", self.shown))
        attributes |= {
            "data-" + re.sub(r"[A-Z]", lambda letter: "-" + letter.group(0).lower(), name)
            for name in re.findall(r"\bdataset\.(\w+)", self.shown)
        }
        # figures.js: ppFields makes them out of the name it is given
        attributes |= {"data-tax", "data-tax-row"}

        written = set(re.findall(r" (data-[\w-]+)[=>]", self.content))
        self.assertEqual(attributes - written - {"data-tax-arrival", "data-tax-base-rate"}, set())
        self.assertIn("data-tax-arrival=", content_of(render(load_document())))
        with without_base_rates(2025):
            self.assertIn("data-tax-base-rate=", content_of(render(example())))
        # and nothing is marked that no script looks for
        self.assertEqual(written - attributes - {"data-part", "data-sale-security"}, set())

    def test_the_named_parts_are_in_the_page(self):
        looked_for = set(re.findall(r"(?:page\.part|rowsOf|showValues)\('([\w-]+)'", self.shown))
        # one of both is shown
        for name in re.findall(r"(?:page\.list|paidLines\.showLines)\('([\w-]+)'", self.shown):
            looked_for |= {name, "no-" + name}
        self.assertEqual(looked_for, set(re.findall(r'data-tax-part="([^"]*)"', self.content)))

        inside = set(re.findall(r"\binside\(\w+, '([\w-]+)'\)", self.shown))
        written = set(re.findall(r'data-part="([^"]*)"', self.content + content_of(render(load_document()))))
        self.assertEqual(inside - written, set())

    def test_the_fields_and_places_of_a_sale_are_in_the_page(self):
        source = self.sources["rendering/optimizer_tab.js"]
        figures = set(re.findall(r"\bwrite\('(\w+)'", source))
        self.assertEqual(figures, set(re.findall(r'<span data-sale="(\w+)">\u2013</span>', self.content)))

        # the fields, and the figures of a single security
        others = set(re.findall(r'\[data-sale="([\w-]+)"\]', source)) | set(re.findall(r"\bcells\.(\w+)", source))
        self.assertEqual(figures | others, set(re.findall(r' data-sale="([^"]*)"', self.content)))

    def test_every_figure_has_a_place_and_every_place_a_figure(self):
        """The names in figures.js and those in the page."""
        source = self.sources["rendering/figures.js"]
        start = source.index("cells('tax', {")
        named = re.findall(r"^\s*(\w+): [A-Z]+,$", source[start : source.index("});", start)], re.MULTILINE)

        self.assertEqual(set(named), {name for _, name in figures_of(self.content)})

    def test_the_names_of_the_totals_are_the_same(self):
        """How they begin, in figures.py and in the scripts: each in one of them."""
        names = (events_id("2024"), pots_id("2024/P"))
        beginnings = [name[: name.index("/") + 1] for name in names]
        written = [found for source in self.sources.values() for found in re.findall(r"'(\w+/)'", source)]
        # the exemption order of the tax return has no place that is made in Python
        self.assertEqual(sorted(written), ["abroad/"] + beginnings)

    def test_every_place_belongs_to_something_in_the_data(self):
        for document in (example(), load_document()):
            html = render(document)
            data = data_of(html)

            known = {"held"} | {row["id"] for row in data["rows"]}
            for row in data["rows"]:
                known |= {str(row["year"]), "%d/%s" % (row["year"], row["portfolio"])}
            for position in data["positions"]:
                known |= {position["id"]}
                known |= {"%s/%d" % (position["id"], number + 1) for number in range(len(position["lots"]))}
            for event in data["sales"] + data["income"]:
                known |= {event["id"], "events/%d" % event["year"]}
                known |= {"events/%d/%s" % (event["year"], event["portfolio"])}
            known |= {payment["id"] for payment in data["payments"]}
            for portfolio, first in data["firstYears"].items():
                for year in range(first, data["year"] + 1):
                    known |= {"pots/%d/%s" % (year, portfolio), "pots/abroad/%d" % year}
                    known |= {"pots/abroad/%d/%s" % (year, portfolio)}

            self.assertEqual({owner for owner, _ in figures_of(content_of(html))} - known, set())

    def test_every_text_is_used(self):
        """The scripts name their texts; those of a status and of a finding are named by what is calculated."""
        texts = dict(labels.PAGE_TEXTS)
        nested = texts["optimizer"]

        used = set(re.findall(r"\btexts\.(\w+)", self.shown.replace("page.texts.optimizer", "")))
        used |= set(re.findall(r"\bdata\.texts\.(\w+)", self.shown))
        # how a payment came to what it was for
        assignment = self.sources["calculating/payments/assignment.js"]
        used |= {name for name in ("automatic", "byHand", "taxReturn") if "'%s'" % name in assignment}

        self.assertEqual(set(texts) - {"optimizer"}, used & set(texts))
        self.assertEqual(used - set(texts) - set(nested) - set(texts["attention"]), set())

        optimizer = self.sources["rendering/optimizer_tab.js"]
        self.assertEqual(set(nested), set(re.findall(r"\btexts\.(\w+)", optimizer)) - {"optimizer"})

    def test_what_a_text_leaves_open_is_filled_by_a_script(self):
        """The names in braces, as in "base rate {year}"."""
        left_open = set(re.findall(r"\{(\w+)\}", json.dumps(labels.PAGE_TEXTS)))
        self.assertGreater(len(left_open), 10)
        self.assertEqual({name for name in left_open if not re.search(r"\b%s: " % name, self.shown)}, set())

        # where a script names the text: this and nothing else
        found = 0
        for script, source in self.sources.items():
            texts = labels.PAGE_TEXTS["optimizer"] if script == "rendering/optimizer_tab.js" else labels.PAGE_TEXTS
            for name, values in re.findall(r"page\.fill\(\s*texts\.(\w+), \{ (.*?) \}", source):
                with self.subTest(script=script, text=name):
                    self.assertEqual(set(re.findall(r"(\w+): ", values)), set(re.findall(r"\{(\w+)\}", texts[name])))
                found += 1
        self.assertGreater(found, 5)

    def test_every_status_and_every_finding_has_a_text(self):
        def statuses_of(source):
            body = source[source.index("function statusOf") :]
            body = body[: body.index("\n    }\n")]
            return {name for line in re.findall(r"return (.*);", body) for name in re.findall(r"'(\w+)'", line)}

        checks, events = (self.sources["calculating/%s.js" % name] for name in ("checks", "events"))
        self.assertEqual(set(labels.PAGE_TEXTS["status"]), statuses_of(checks) | statuses_of(events))

        # of a tax return the first one that holds for one of its lines: each of them but the one of a bank in Germany
        listed = re.search(r"const STATUSES = \[(.*?)\]", self.sources["rendering/sales_section.js"]).group(1)
        self.assertEqual(set(re.findall(r"'(\w+)'", listed)), statuses_of(events) - {"open"})

        body = checks[checks.index("function findingsOf") :]
        found = set(re.findall(r"find\('(\w+)'", body)) | {"zeroPaid", "noFundPaid"}
        # a status that needs attention, and what keeps a payment from being assigned
        found |= {"open", "unknown", "differs"} | {obstacle.value for obstacle in Obstacle}
        self.assertEqual(set(labels.PAGE_TEXTS["findings"]), found)


if __name__ == "__main__":
    unittest.main()
