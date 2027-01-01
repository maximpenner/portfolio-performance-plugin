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
from rendering.figures import events_id, external_id, orders_id, pots_id, tranche_id
from rendering.page import CALCULATION, RENDERING

TABS = ["Instructions", "Location", "Exemption Order", "Loss Pots", "Security Type", "Tax Rate", "Vorabpauschale"]
TABS += ["Taxable Events", "Tranches", "Sale Optimizer", "Checks"]
# the tabs that stand under a common name
GROUPS = {"Account": TABS[1:4], "Taxes": TABS[4:8]}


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

    def test_some_tabs_stand_under_a_common_name(self):
        """What is entered for a securities account, and what the taxes follow from. The others stand for themselves."""
        found = re.findall(r'<pp-tab label="([^"]*)"(?: group="([^"]*)")?>', content_of(render(example())))

        self.assertEqual([label for label, _ in found], TABS)
        for name, tabs in GROUPS.items():
            self.assertEqual([label for label, group in found if group == name], tabs)
        self.assertEqual([label for label, group in found if not group], [TABS[0], *TABS[8:]])
        # the instructions name the tabs in the same order
        self.assertEqual([name for name, _ in labels.USE], TABS[1:])

    def test_the_name_of_a_security_is_escaped(self):
        # the sample has "<AG>" in it
        html = render(load_document())
        self.assertNotIn("<AG>", html)
        self.assertIn("Example &lt;AG&gt;", content_of(html))

    def test_a_vorabpauschale_has_one_remark_in_both_tabs(self):
        """The fields of both tabs have the name of the same line; everything else has a field in one of them."""
        html = render(example())
        lines = [re.findall(r'data-tax-remark="([^"]*)"', tab_of(html, name)) for name in TABS]

        obligations, payments = (lines[TABS.index(name)] for name in ("Vorabpauschale", "Taxable Events"))
        rows = {"2023/P/S", "2024/P/S", "2024/Q/S", "2025/P/S", "2025/Q/S"}
        self.assertEqual(set(obligations) & set(payments), rows)
        # each bank in the year of the base rate
        self.assertEqual(set(obligations) - rows, {"2023/P", "2024/P", "2024/Q", "2025/P", "2025/Q"})
        # the only sale, all that is taxed at its bank in this year, and the only payment
        self.assertLessEqual({"events/2025/Q", "sale", "tax"}, set(payments))
        pots, tranches = (lines[TABS.index(name)] for name in ("Loss Pots", "Tranches"))
        self.assertEqual(sum(len(found) for found in lines), sum(map(len, (obligations, payments, pots, tranches))))
        self.assertFalse({*pots, *tranches} & {*obligations, *payments})
        for found in (obligations, payments, pots):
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

        tabs = ("Location", "Loss Pots", "Exemption Order", "Vorabpauschale", "Taxable Events", "Tranches")
        for name in (*tabs, "Sale Optimizer"):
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
            r'data-tax-notice="attention" data-tax-tab="Vorabpauschale" hidden></div>',
            r'data-tax-notice="open-again" hidden>',
            r'<div data-tax-part="owed" hidden>',
            r'data-tax-part="no-owed" hidden>',
            r'<span class="pp-chip" data-tax-calculation="2024/P/S" hidden>',
            r'<div data-tax-part="payments" hidden>',
            r'data-tax-part="no-payments" hidden>',
            r'<div data-tax-part="suggestions" hidden>',
            r'<div data-tax-part="findings" hidden>',
            r'data-tax-part="no-findings" hidden>',
            r'data-tax-part="forget" hidden>',
            r'<div hidden><div data-tax-window="tranche">',
        ):
            self.assertIn(hidden, content)

    def test_a_tab_that_findings_refer_to_has_a_place_for_their_number_at_its_top(self):
        content = content_of(render(example()))
        place = r'<div class="pp-notice pp-notice-warning" data-tax-notice="attention" data-tax-tab="([^"]*)" hidden>'

        at_top = re.findall(r'<pp-tab label="([^"]*)"[^>]*>%s</div>' % place, content)
        # neither the tabs that no finding is about, nor the one that lists them
        named = ["Exemption Order", "Loss Pots", "Security Type", "Vorabpauschale", "Taxable Events", "Tranches"]
        self.assertEqual(at_top, [(tab, tab) for tab in named])
        self.assertEqual(len(re.findall(place, content)), len(named))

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
        words |= {"Tax return for", "Location", "Remark", "Reference", "Securities accounts in the sums"}
        words |= {"Step", "With the figures", "Check", "Finding", "About", "Tab", "More"}
        words |= {"Bought on", "Booked for", "Held at its end in", "Paid from (EUR)", "The shares"}
        words |= {"Payment", "Was for", "Note", "What"}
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
        self.assertIn('value="5,5" class="pp-input pp-number" id="tax-rate-surcharge"', html)
        self.assertIn('placeholder="0,00"', html)
        self.assertEqual(data_of(html)["format"], {"decimalSeparator": ",", "groupingSeparator": "."})

    def test_a_file_without_transactions(self):
        html = render(replace(load_document(), transactions=()))

        for name in TABS[1:-1]:
            self.assertEqual(text_of(tab_of(html, name)), "The file has no transactions with securities.", name)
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

    def test_no_field_is_marked_for_holding_an_entry(self):
        """In every tab alike: an entry stands in its field, what is calculated is the grey text of an empty one."""
        shared = (PLUGIN.parents[1] / "shared" / "web" / "pp-fields.js").read_text(encoding="utf-8")
        self.assertNotIn("pp-entered", self.shown + shared)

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

    def test_what_is_added_up_over_the_accounts_is_written_into_the_places_of_its_year(self):
        source = self.sources["rendering/figures.js"]
        written = "Object.keys(results.%s).forEach((year) => write('%s' + year, results.%s[year]));"

        for name, place in (("orders", orders_id(2024)), ("pots", pots_id("2024"))):
            self.assertIn(written % (name, place[: -len("2024")], name), source)

    def test_the_accounts_in_the_sums_of_a_year_are_named_in_the_order_of_every_tab(self):
        source = self.sources["rendering/figures.js"]
        for line in (
            "const accounts = page.all('[data-tax-accounts]');",
            "const [sums, year] = place.dataset.taxAccounts.split('/');",
            "const inSums = results[sums][year] ? results[sums][year].accounts : [];",
            "const names = page.byAccount(inSums, (account) => account).map((account) => data.names[account]);",
            "place.textContent = names.join(', ');",
            "        writeAccounts(results);\n",
        ):
            self.assertIn(line, source)
        # the places are named as the sums in the results, and as their figures
        places = set(re.findall(r' data-tax-accounts="([^"]*)"', self.content))
        self.assertEqual({place.split("/")[0] for place in places}, {"orders", "pots"})
        self.assertLessEqual(places, {name for name, _ in figures_of(self.content)})

    def test_the_scripts_take_the_years_of_a_bank_by_its_securities_account(self):
        """Every account is a bank, also one abroad: its years have the names of its lines."""
        for name, line in (
            ("rendering/figures.js", "bank.years.forEach((year) => write('pots/' + year.id, year))"),
            ("rendering/loss_pots_tab.js", "const line = lines.get(year.id);"),
            ("rendering/loss_pots_tab.js", "line.company.placeholder = fields.format(year.left.company, 2);"),
            ("rendering/loss_pots_tab.js", "line.other.placeholder = fields.format(year.left.other, 2);"),
            ("rendering/windows.js", "const year = years.find((one) => one.id === id);"),
            ("rendering/windows.js", "year.steps.filter((step) => step.taxable !== 0).forEach((step) => potSteps.add("),
            ("rendering/optimizer_tab.js", "banks.find((one) => one.portfolio === portfolio.value)"),
        ):
            self.assertIn(line, self.sources[name], name)

    def test_the_names_of_the_totals_are_the_same(self):
        """How they begin, in figures.py and in the scripts."""
        names = (events_id("2024"), external_id("2024/P"), orders_id(2024), pots_id("2024/P"), tranche_id("first"))
        beginnings = {name[: name.index("/") + 1] for name in names}
        written = {found for source in self.sources.values() for found in re.findall(r"'(\w+/)'", source)}
        # where the losses of all banks abroad were entered before: no place has this name
        self.assertEqual(written, {"abroad/"} | beginnings)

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
            # a Vorabpauschale is taxed in the year of its virtual gain
            taxed = [(row["receivedIn"], row["portfolio"]) for row in data["rows"]]
            for event in data["sales"] + data["income"]:
                known |= {event["id"]}
                taxed.append((event["year"], event["portfolio"]))
            for year, portfolio in taxed:
                known |= {"events/%d" % year, "events/%d/%s" % (year, portfolio)}
                # also in a year that has not begun: the exemption order can be entered for it
                known |= {"pots/%d/%s" % (year, portfolio), "orders/%d" % year}
            known |= {payment["id"] for payment in data["payments"]}
            for portfolio, first in data["firstYears"].items():
                # up to the next year: it shows what is carried into it
                for year in range(first, data["year"] + 2):
                    # of all securities accounts together
                    known |= {"pots/%d" % year}
                    known |= {"pots/%d/%s" % (year, portfolio), "orders/%d" % year}
                    # losses from elsewhere can be entered for it, and are taxed there
                    known |= {"external/%d/%s" % (year, portfolio)}
                    known |= {"events/%d" % year, "events/%d/%s" % (year, portfolio)}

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
        self.assertEqual(used - set(texts) - set(nested), set())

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

        # of all that is taxed at a bank in a year the first one that holds for one of its lines: each of them
        listed = re.search(r"const STATUSES = \[(.*?)\]", self.sources["rendering/owed_section.js"], re.DOTALL)
        names = re.findall(r"'(\w+)'", listed.group(1))
        self.assertEqual((set(names), len(names)), (set(labels.PAGE_TEXTS["status"]), len(set(names))))

        body = checks[checks.index("function findingsOf") :]
        found = set(re.findall(r"find\('(\w+)'", body)) | {"zeroPaid", "noFundPaid"}
        # a status that needs attention, and what keeps a payment from being assigned
        found |= {"open", "unknown", "differs"} | {obstacle.value for obstacle in Obstacle}
        self.assertEqual(set(labels.PAGE_TEXTS["findings"]), found)

    def test_every_finding_names_the_tabs_it_refers_to(self):
        """A tab says how many findings name it: each finding names the tabs that show what it is about."""
        tabs = labels.PAGE_TEXTS["findingTabs"]
        self.assertEqual(set(tabs), set(labels.PAGE_TEXTS["findings"]))

        payments = {"no_security", "not_held", "several_accounts", "noRate", "moreThanPaid", "suggested"}
        named = {
            "Exemption Order": {"orderOverused"},
            "Loss Pots": {"lossesOverused"},
            "Security Type": {"noFundPaid"},
            "Vorabpauschale": {"unknown", "zeroPaid"},
            "Taxable Events": {"open", "differs", "zeroPaid", "noFundPaid", "events", "noGain"} | payments,
            "Tranches": {"noCost", "noPrice", "before2018", "underWay", "delivery"},
            "Checks": {"gone"},
        }
        # also a Vorabpauschale that cannot be calculated: the tab counts it among what is to check
        named["Taxable Events"] |= {"unknown", "lossesOverused", "orderOverused"}
        for tab, kinds in named.items():
            self.assertEqual({kind for kind in tabs if tab in tabs[kind]}, kinds, tab)
        # no other tab, none twice, and in the order of the page
        self.assertEqual(list(named), [tab for tab in TABS if tab in named])
        for kind, of_kind in tabs.items():
            self.assertEqual(of_kind, [tab for tab in named if tab in of_kind], kind)

    def test_a_tab_counts_the_findings_that_name_it(self):
        """Not all of them: what is found for another tab is said there."""
        script = self.sources["rendering/checks_tab.js"]

        self.assertIn("return texts.findingTabs[finding.kind];", script)
        self.assertIn("const tab = notice.dataset.taxTab;", script)
        self.assertIn("results.findings.filter((finding) => tabsOf(finding).includes(tab)).length;", script)
        self.assertIn("const text = count === 1 ? texts.attention.one : texts.attention.several;", script)
        self.assertIn("page.say(notice, count === 0 ? '' : page.fill(text, { count: count }));", script)
        # the list of them names the tabs of each
        self.assertIn("aboutOf(finding), tabNamesOf(finding), page.words(written[1])]);", script)
        self.assertIn("page.words(tabsOf(finding).map((tab) => tab.replace(/ /g, '\\u00a0')).join(', '));", script)
        # and no other script writes into these places
        self.assertEqual(self.shown.count('data-tax-notice="attention"'), 1)
        self.assertEqual(
            (labels.PAGE_TEXTS["attention"]["one"], labels.PAGE_TEXTS["attention"]["several"]),
            (
                "1 point in this tab needs attention: see the tab \u201cChecks\u201d.",
                "{count} points in this tab need attention: see the tab \u201cChecks\u201d.",
            ),
        )


if __name__ == "__main__":
    unittest.main()
