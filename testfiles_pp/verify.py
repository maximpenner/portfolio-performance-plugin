#!/usr/bin/env python3
"""Checks the plugins with a test file that was opened in Portfolio Performance.

    python3 testfiles_pp/verify.py                  the input that "Save Input" wrote last
    python3 testfiles_pp/verify.py <input.json>...  these inputs
    python3 testfiles_pp/verify.py --show [file]    what must come out of the test files, as tables

How to use it: open a test file of this folder in Portfolio Performance, open
the plugin "Save Input" there, then run this script. The plugin saves only if
"save_to_file" is true in its plugin.json. The script finds out by the name of
the file which test file the input belongs to, and checks:

- Portfolio Performance read the file as it was written: the bookings it
  hands to a plugin are those of the story of the file.
- The plugin "taxes_germany" calculates the tranches the story says are left.
- The checks of that plugin fail exactly where the story says they must.
- Its loss pots are those of the story, if everything is entered that the
  story says. Only for loss_pots.xml and sales.xml, and only with "node" or "gjs".
- So is the tax on each sale, what was paid of it and how it stands. Only for
  sales.xml, and only with one of both.
- The plugins "taxes_germany" and "sanity_check" turn the input into a page
  that says whether something is wrong.

The exit code is 0 if everything is in order, otherwise 1.
"""

import json
import subprocess
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

# no __pycache__ folders between the files of the repository
sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
PLUGINS = HERE.parent / "plugins"
TAXES = PLUGINS / "python" / "taxes_germany"
EXPECTED = HERE / "expected"
SAVED_INPUT = HERE.parent / "local" / "save_input" / "output" / "input.json"

# the plugins that are run with the input, each with a text of its page and when the page says it: True if nothing
# is wrong, False if something is
PAGES = {
    "taxes_germany": ("The tranches do not add up", False),
    "sanity_check": ("No problems found", True),
}

# a price can be a division that never ends
PRICE_TOLERANCE = Decimal("0.000001")
# amounts that are the same when they are written with two decimals; a bit more, because half a cent itself can be
# rounded up or down
HALF_A_CENT = 0.005 + 1e-9
TIMEOUT_SECONDS = 60

# the library shared by all plugins, what runs the scripts of a page without one, and the plugin "taxes_germany"
for folder in (PLUGINS / "shared" / "python", PLUGINS / "shared" / "testing", TAXES):
    sys.path.insert(0, str(folder))

from page_scripts import ENGINE, run_scripts  # noqa: E402
from parse import Document, TransactionKind, UnsupportedInput, read_document  # noqa: E402

from calculating import Results, calculate  # noqa: E402
from calculating.lump_sum.rules import FundType  # noqa: E402
from rendering import labels  # noqa: E402
from rendering.figures import account_id  # noqa: E402
from rendering.page import CALCULATION  # noqa: E402
from rendering.page_data import page_data  # noqa: E402

Problems = List[str]
Expectation = Dict[str, Any]


def expectations() -> Dict[str, Expectation]:
    """What must come out of each test file, by the name of the file."""
    found = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(EXPECTED.glob("*.json"))]
    return {expectation["file"]: expectation for expectation in found}


# ---------------------------------------------------------------- bookings


def check_bookings(document: Document, expectation: Expectation) -> Problems:
    """Did Portfolio Performance read every booking of the story, and nothing else?"""
    handed = Counter(
        (
            transaction.date_time.isoformat(timespec="minutes"),
            transaction.kind.value,
            transaction.security.name if transaction.security else None,
            transaction.portfolio.name if transaction.portfolio else None,
            transaction.target_portfolio.name if transaction.target_portfolio else None,
            _number(transaction.shares) if transaction.shares else None,
            "%.2f" % transaction.amount.amount,
            transaction.amount.currency,
        )
        for transaction in document.transactions
    )
    told = Counter(
        (
            booking["date"],
            booking["kind"],
            booking.get("security"),
            booking.get("securities_account"),
            booking.get("target"),
            booking.get("shares"),
            booking["amount"],
            booking["currency"],
        )
        for booking in expectation["bookings"]
    )

    problems = ["not handed over: %s" % _words(booking) for booking in sorted((told - handed).elements(), key=str)]
    problems += ["not in the story: %s" % _words(booking) for booking in sorted((handed - told).elements(), key=str)]
    return problems


def _words(booking: Tuple) -> str:
    return " ".join(str(part) for part in booking if part is not None)


# ---------------------------------------------------------------- tranches

# securities account and security
Key = Tuple[str, str]
# day of the purchase, shares, price of one share
Row = Tuple[str, Decimal, Optional[Decimal]]


def check_tranches(results: Results, expectation: Expectation) -> Problems:
    calculated: Dict[Key, List[Row]] = {
        (held.portfolio.name, held.security.name): [
            (tranche.acquired.date().isoformat(), tranche.shares, tranche.price) for tranche in held.position.tranches
        ]
        for held in results.positions
    }
    told: Dict[Key, List[Row]] = {
        (entry["securities_account"], entry["security"]): [
            (tranche["acquired"], Decimal(tranche["shares"]), Decimal(tranche["price"]))
            for tranche in entry["tranches"]
        ]
        for entry in expectation["tranches"]
    }

    problems: Problems = []
    for key in sorted(set(calculated) | set(told)):
        name = "%s, %s" % key
        if key not in calculated:
            problems.append("%s: no tranches, %d are expected" % (name, len(told[key])))
        elif key not in told:
            problems.append("%s: %d tranches, none are expected" % (name, len(calculated[key])))
        elif len(calculated[key]) != len(told[key]):
            problems.append("%s: %d tranches, %d are expected" % (name, len(calculated[key]), len(told[key])))
        else:
            problems += [
                "%s, tranche %d: %s, expected is %s" % (name, number, _row(is_), _row(must))
                for number, (is_, must) in enumerate(zip(calculated[key], told[key]), start=1)
                if not _same(is_, must)
            ]
    return problems


def _same(is_: Row, must: Row) -> bool:
    return (
        is_[0] == must[0]
        and is_[1] == must[1]
        and is_[2] is not None
        and must[2] is not None
        and abs(is_[2] - must[2]) <= PRICE_TOLERANCE
    )


def _row(row: Row) -> str:
    return "%s shares of %s at %s" % (_number(row[1]), row[0], "?" if row[2] is None else _number(row[2]))


# ------------------------------------------------------------------ checks


def check_checks(results: Results, expectation: Expectation) -> Problems:
    """Do the checks of the plugin fail where the story says, and only there?"""
    problems: Problems = []

    failed = [number for number, step in enumerate(results.booking.steps, start=1) if not step.is_ok]
    if failed != expectation["failing_steps"]:
        problems.append(
            "the check fails after the transactions %s, expected is %s"
            % (failed or "none", expectation["failing_steps"] or "none")
        )

    if results.compared_on is None:
        return problems + ["Portfolio Performance handed over no shares of its own to compare with"]

    differing = sorted(
        (comparison.portfolio.name, comparison.security.name)
        for comparison in results.comparisons
        if not comparison.is_ok
    )
    told = sorted((entry["securities_account"], entry["security"]) for entry in expectation["failing_comparisons"])
    if differing != told:
        problems.append(
            "the shares differ from those of Portfolio Performance for %s, expected is %s"
            % (differing or "none", told or "none")
        )
    return problems


# --------------------------------------------------------------- loss pots

# The figures of a year in the tab, in its order: the name in the expectation, the title of the column, and where the
# calculation of the page has the figure
LOSS_FIGURES: List[Tuple[str, str, Callable[[Dict[str, Any]], float]]] = [
    ("company_at_start", labels.COMPANY_AT_START, lambda year: year["carried"]["company"]),
    ("other_at_start", labels.OTHER_AT_START, lambda year: year["carried"]["other"]),
    ("company_new", labels.COMPANY_NEW, lambda year: year["companyNew"]),
    ("other_new", labels.OTHER_NEW, lambda year: year["otherNew"]),
    ("external", labels.EXTERNAL_LOSSES, lambda year: year["external"]),
    ("company_used", labels.COMPANY_USED, lambda year: year["companyUsed"]),
    ("other_used", labels.OTHER_USED, lambda year: year["otherUsed"]),
    # no column: the window "Details" has the tax on it, step by step
    ("taxed", "Taxed after losses (in no column)", lambda year: year["taxed"]),
    ("company_at_end", labels.COMPANY_AT_END, lambda year: year["company"]),
    ("other_at_end", labels.OTHER_AT_END, lambda year: year["other"]),
]


def _calculated(document: Document, results: Results, entered: Dict[str, Any]) -> Dict[str, Any]:
    """What the page of the plugin calculates with these entries."""
    data = page_data(results, document.file, document.gui)
    calls = [["ppTaxResults", "calculate", [data, entered]]]
    (calculated,) = run_scripts([TAXES / name for name in CALCULATION], calls)
    return calculated


def check_losses(document: Document, results: Results, expectation: Expectation) -> Optional[Problems]:
    """The losses and the tax of each year, after everything was entered. None if this computer cannot run it."""
    if ENGINE is None:
        return None

    told = expectation["losses"]
    calculated = _calculated(document, results, _entered(document, told))

    names = {portfolio.uuid: portfolio.name for portfolio in document.portfolios}
    years = {(names[bank["portfolio"]], year["year"]): year for bank in calculated["banks"] for year in bank["years"]}
    problems: Problems = []
    for must in told["years"]:
        year = years.get((must["bank"], must["year"]))
        if year is None:
            problems.append("%s: not calculated" % _bank_and_year(must))
            continue
        problems += [
            "%s: %s %.2f, expected is %s" % (_bank_and_year(must), title, figure_of(year), must[name])
            for name, title, figure_of in LOSS_FIGURES
            if abs(figure_of(year) - float(must[name])) >= HALF_A_CENT
        ]
    return problems


def _entered(document: Document, told: Dict[str, Any]) -> Dict[str, Any]:
    """What the story says is entered, as the plugin keeps it: parsing/entries.js."""
    securities = {security.name: security.uuid for security in document.securities}
    portfolios = {portfolio.name: portfolio.uuid for portfolio in document.portfolios}
    pots: Dict[str, Dict[str, float]] = {}

    for entry in told["entered"]:
        pots[account_id(entry["year"], portfolios.get(entry["bank"], ""))] = {
            name: float(entry[key])
            for key, name in (("company_at_start", "company"), ("other_at_start", "other"), ("external", "external"))
            if key in entry
        }
    return {
        "fundTypes": {securities.get(name, ""): FundType.COMPANY_SHARE.value for name in told["company_shares"]},
        "abroad": {portfolios.get(name, ""): True for name in told["abroad"]},
        "lossPots": pots,
    }


def _bank_and_year(entry: Dict[str, Any]) -> str:
    return "%s, %d" % (entry["bank"], entry["year"])


# --------------------------------------------------------- tax on the sales

# the figures of a sale in the tab: the name in the expectation and in the calculation, and the title of the column
TAX_FIGURES = [("tax", labels.TAX_OWED), ("paid", labels.TAX_PAID), ("open", labels.OPEN)]


def check_taxes(document: Document, results: Results, expectation: Expectation) -> Optional[Problems]:
    """The tax on each sale, what was paid of it and how it stands. None if this computer cannot run it."""
    if ENGINE is None:
        return None

    told = expectation["taxes"]
    # a sale by its bank and its day, a payment by its day
    sales = {
        (transaction.portfolio.name, transaction.date.isoformat()): transaction.uuid
        for transaction in document.transactions
        if transaction.kind is TransactionKind.SALE and transaction.portfolio
    }
    payments = {
        transaction.date.isoformat(): transaction.uuid
        for transaction in document.transactions
        if transaction.kind in (TransactionKind.TAX, TransactionKind.TAX_REFUND, TransactionKind.REMOVAL)
    }

    portfolios = {portfolio.name: portfolio.uuid for portfolio in document.portfolios}

    transactions: Dict[str, List[str]] = {}
    amounts: Dict[str, Dict[str, float]] = {}
    for entry in told["payments"]:
        sale, payment = sales.get((entry["bank"], entry["sale"]), ""), payments.get(entry["payment"], "")
        transactions.setdefault(sale, []).append(payment)
        amounts.setdefault(sale, {})[payment] = float(entry["part"])
    entered = {
        **_entered(document, expectation["losses"]),
        "taxTransactions": transactions,
        "taxAmounts": amounts,
        "exemptionOrders": {
            account_id(entry["year"], portfolios.get(entry["bank"], "")): float(entry["order"])
            for entry in told["orders"]
        },
    }
    # dividends and interest are events too: the story has no figures for them
    calculated = _calculated(document, results, entered)["events"]
    events = {event["id"]: event for event in calculated if event["kind"] == "sale"}

    problems: Problems = []
    for must in told["sales"]:
        name = "%s, sale of %s" % (must["bank"], must["sale"])
        event = events.pop(sales.get((must["bank"], must["sale"]), ""), None)
        if event is None or event["tax"] is None:
            problems.append("%s: not calculated" % name)
            continue
        problems += [
            "%s: %s %.2f, expected is %s" % (name, title, event[figure], must[figure])
            for figure, title in TAX_FIGURES
            if abs(event[figure] - float(must[figure])) >= HALF_A_CENT
        ]
        if event["status"] != must["status"]:
            problems.append('%s: "%s", expected is "%s"' % (name, event["status"], must["status"]))
    return problems + ["not in the story: a sale of %d" % event["year"] for event in events.values()]


# ------------------------------------------------------------------- pages


def check_pages(input_file: Path, expectation: Expectation) -> Problems:
    """Does each plugin turn the input into a page?"""
    problems: Problems = []
    nothing_wrong = not expectation["failing_steps"] and not expectation["failing_comparisons"]

    for plugin, (verdict, says_it_if_right) in PAGES.items():
        script = PLUGINS / "python" / plugin / (plugin + ".py")
        with open(input_file, "rb") as stream:
            run = subprocess.run(
                [sys.executable, "-B", str(script)],
                stdin=stream,
                capture_output=True,
                timeout=TIMEOUT_SECONDS,
                check=False,
            )
        page = run.stdout.decode("utf-8", errors="replace")

        if run.returncode != 0:
            last_line = run.stderr.decode("utf-8", errors="replace").strip().splitlines()[-1:]
            problems.append("%s ends with code %d: %s" % (plugin, run.returncode, " ".join(last_line)))
        elif not page.startswith("<!DOCTYPE html>"):
            problems.append("%s returns no page" % plugin)
        elif (verdict in page) != (nothing_wrong == says_it_if_right):
            says = "says" if verdict in page else "does not say"
            problems.append('%s: the page %s "%s"' % (plugin, says, verdict))
    return problems


# ----------------------------------------------------------------- running


def checks_of(
    input_file: Path, document: Document, results: Results, expectation: Expectation
) -> Iterator[Tuple[str, Optional[Problems]]]:
    """Each check with what it found; None for one that cannot be run on this computer."""
    yield "bookings read by Portfolio Performance", check_bookings(document, expectation)
    yield "tranches", check_tranches(results, expectation)
    yield "checks of the plugin", check_checks(results, expectation)
    if "losses" in expectation:
        yield "loss pots", check_losses(document, results, expectation)
    if "taxes" in expectation:
        yield "tax on the sales", check_taxes(document, results, expectation)
    yield "pages of the plugins", check_pages(input_file, expectation)


def verify(input_file: Path) -> bool:
    try:
        with open(input_file, encoding="utf-8") as stream:
            document = read_document(stream)
    except (OSError, ValueError, UnsupportedInput) as error:
        print("%s\nFAILED cannot be read: %s" % (input_file, error))
        return False

    expectation = expectations().get(document.file.label)
    print("%s: input of %s" % (input_file, document.file.label))
    if expectation is None:
        print("FAILED not a test file of this folder; these are: %s" % ", ".join(sorted(expectations())))
        return False

    in_order = True
    for title, problems in checks_of(input_file, document, calculate(document), expectation):
        if problems is None:
            print("not run: %s, neither node nor gjs is installed" % title)
            continue
        print("%-6s %s" % ("FAILED" if problems else "ok", title))
        for problem in problems[:20]:
            print("       " + problem)
        if len(problems) > 20:
            print("       ... and %d more" % (len(problems) - 20))
        in_order = in_order and not problems
    return in_order


def show(only: Optional[str] = None) -> bool:
    """What must come out of the test files, to compare with the page of the plugin by eye.

    :param only: the name of one test file, with or without ".xml"
    """
    chosen = [
        expectation
        for name, expectation in expectations().items()
        if only is None or only in (name, Path(name).stem)
    ]
    if not chosen:
        print("not a test file of this folder: %s; these are: %s" % (only, ", ".join(sorted(expectations()))))
        return False

    for expectation in chosen:
        print("%s: %s" % (expectation["file"], expectation["title"]))
        print("  " + expectation["purpose"])
        for entry in expectation["tranches"]:
            shares = sum(Decimal(tranche["shares"]) for tranche in entry["tranches"])
            count = len(entry["tranches"])
            print("\n  %s, %s: %d %s, %s shares" % (
                entry["securities_account"], entry["security"], count, "tranche" if count == 1 else "tranches",
                _number(shares)))
            print("    %-8s %-12s %14s %16s" % ("Sold as", "Acquired", "Shares", "Price per share"))
            for number, tranche in enumerate(entry["tranches"], start=1):
                print("    %-8d %-12s %14s %16s" % (number, tranche["acquired"], tranche["shares"], tranche["price"]))
        if expectation["failing_steps"]:
            print("\n  The check must fail after the transactions %s." % expectation["failing_steps"])
        for entry in expectation["failing_comparisons"]:
            print("  The shares must differ from those of Portfolio Performance: %s, %s." % (
                entry["securities_account"], entry["security"]))
        if "losses" in expectation:
            _show_losses(expectation["losses"])
        if "taxes" in expectation:
            _show_taxes(expectation["taxes"])
        print()
    return True


def _show_losses(losses: Dict[str, Any]) -> None:
    print("\n  To enter in the plugin:")
    print("    %s: %s for %s" % (
        labels.TAB_SECURITY_TYPE, labels.FUND_TYPE_LABELS[FundType.COMPANY_SHARE],
        ", ".join(losses["company_shares"])))
    print("    %s: %s for %s" % (labels.TAB_LOCATION, labels.ABROAD, ", ".join(losses["abroad"])))
    for entry in losses["entered"]:
        amounts = ["%s %s" % (title, entry[name]) for name, title, _ in LOSS_FIGURES if name in entry]
        print("    %s: %s: %s" % (labels.TAB_LOSS_POTS, _bank_and_year(entry), ", ".join(amounts)))

    print("\n  What the tab %s must show then:" % labels.TAB_LOSS_POTS)
    for year in losses["years"]:
        print("    %s" % _bank_and_year(year))
        for name, title, _ in LOSS_FIGURES:
            print("      %-34s %12s" % (title, year[name]))


def _show_taxes(taxes: Dict[str, Any]) -> None:
    if taxes["orders"]:
        print("\n  To enter in the tab %s:" % labels.TAB_ORDERS)
    for entry in taxes["orders"]:
        print("    %s: %s" % (_bank_and_year(entry), entry["order"]))

    print("\n  To enter in the tab %s, under %s:" % (labels.TAB_PAYMENTS, labels.OWED_HEADING))
    for entry in taxes["payments"]:
        print("    %s, sale of %s: %s of the payment of %s" % (
            entry["bank"], entry["sale"], entry["part"], entry["payment"]))

    print("\n  What it must show then:")
    print("    %-16s %-12s %10s %10s %10s  %s" % (
        labels.BANK, "Sale", *(title for _, title in TAX_FIGURES), labels.STATUS))
    for sale in taxes["sales"]:
        print("    %-16s %-12s %10s %10s %10s  %s" % (
            sale["bank"], sale["sale"], *(sale[name] for name, _ in TAX_FIGURES),
            labels.PAGE_TEXTS["status"][sale["status"]]))


def _number(value: Decimal) -> str:
    """Without zeros at the end: 2.50 as 2.5, 10.00 as 10."""
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def main() -> int:
    arguments = sys.argv[1:]

    if arguments[:1] == ["--show"] and len(arguments) <= 2:
        return 0 if show(*arguments[1:]) else 1
    if any(argument.startswith("-") for argument in arguments):
        print(__doc__.strip(), file=sys.stderr)
        return 2

    in_order = [verify(Path(argument)) for argument in arguments or [str(SAVED_INPUT)]]
    return 0 if all(in_order) else 1


if __name__ == "__main__":
    sys.exit(main())
