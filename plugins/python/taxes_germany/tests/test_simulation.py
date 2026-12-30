"""Long lists of transactions made by chance, with the tax payments for them, against a calculation of its own.

Two banks in Germany and two abroad, seven years, and more than a thousand
bookings for each list. ``Reckoner`` calculates what is owed once more: it shares
no code with the plugin. The lists are the same in every run.
"""

import json
import random
import unittest
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Dict, List, Optional

from page_parts import figures_of, render, tab_of
from support import BUY, SELL, account, booking, document, portfolio, run, security, with_entries

from builders import quotes
from page_scripts import needs_engine
from parse import TransactionKind as Kind

from calculating import calculate
from rendering.page_data import page_data

SEEDS = (1, 2, 3)
FIRST_YEAR, TODAY = 2019, date(2026, 6, 1)

RATE = Decimal("0.26375")
CENT = Decimal("0.01")
# in percent; not above zero: no Vorabpauschale
BASE_RATES = {2019: "0.52", 2020: "0.07", 2021: "-0.45", 2022: "-0.05", 2023: "2.55", 2024: "2.29", 2025: "2.53"}

DEPOTS = {name: portfolio(name, account("cash " + name)) for name in ("G1", "G2", "F1", "F2")}
ABROAD = ("F1", "F2")
STOCKS = [security("stock%d" % number, "Stock %d" % number) for number in range(4)]
OTHER = security("bond", "Bond")


def price_at(year: int, is_last: bool) -> Decimal:
    """Of both funds. They fall in some years: then there is no Vorabpauschale."""
    course = {2019: 50, 2020: 60, 2021: 55, 2022: 70, 2023: 62, 2024: 80, 2025: 78, 2026: 95, 2027: 96}
    return Decimal(course[year + 1 if is_last else year])


FUNDS = [
    security(
        name,
        name,
        prices=quotes(
            *(
                pair
                for year in range(FIRST_YEAR, TODAY.year + 1)
                for pair in (
                    ("%d-01-02" % year, str(price_at(year, False))),
                    *([("%d-12-30" % year, str(price_at(year, True)))] if year < TODAY.year else []),
                )
            )
        ),
    )
    for name in ("fund0", "fund1")
]


@dataclass
class Booked:
    """What happened, and what the reckoner says about it."""

    id: str
    day: date
    # "buy", "sell" or "dividend"
    kind: str
    depot: str
    security: object
    shares: int = 0
    price: Decimal = Decimal(0)
    fee: Decimal = Decimal(0)

    taxable: Decimal = Decimal(0)
    # what is taxed of it after the losses; below zero if tax comes back
    tax: Decimal = Decimal(0)
    # the tax a bank in Germany took with it, and the one of another country
    booked: Decimal = Decimal(0)
    foreign: Decimal = Decimal(0)
    entered: Optional[Decimal] = None
    payments: Dict[str, Decimal] = field(default_factory=dict)

    @property
    def is_abroad(self) -> bool:
        return self.depot in ABROAD

    @property
    def owed(self) -> Decimal:
        return self.tax if self.entered is None else self.entered

    @property
    def paid(self) -> Decimal:
        return sum(self.payments.values(), self.booked)

    @property
    def is_settled(self) -> bool:
        return abs(self.paid - self.owed) <= max(Decimal(1), abs(self.owed) / 10)

    @property
    def status(self) -> str:
        if self.payments or self.booked:
            if self.is_settled:
                return "paid"
            return "pending" if self.is_abroad and self.paid < self.owed else "differs"
        if self.owed == 0:
            return "nothing"
        return "refund" if self.owed < 0 else "pending" if self.is_abroad else "open"

    @property
    def open(self) -> Decimal:
        left = Decimal(0) if self.status == "paid" else self.owed - self.paid
        return min(left, Decimal(0)) if self.owed < 0 else max(left, Decimal(0))


def cents(value: Decimal) -> Decimal:
    return value.quantize(CENT, ROUND_HALF_UP)


def bookings_of(chance: random.Random, seed: int) -> List[Booked]:
    """At most one on a day, so that their order is never in doubt, and none around the end of a year."""
    held: Dict[tuple, int] = defaultdict(int)
    made: List[Booked] = []
    day = date(FIRST_YEAR, 1, 10)

    while day < TODAY:
        day += timedelta(days=chance.choice((1, 1, 2, 3)))
        if day >= TODAY or (day.month, day.day) < (1, 5) or (day.month, day.day) > (12, 28):
            continue
        depot = chance.choice(list(DEPOTS))
        what = chance.choice([*STOCKS, OTHER, *FUNDS])
        shares = held[depot, what.uuid]
        name = "list %d, %d: %s" % (seed, len(made), depot)
        near = int(price_at(day.year, False)) if what in FUNDS else 40 + 5 * (day.year - FIRST_YEAR)
        # it rises over the years, so that most sales bring a gain; the losses still cover some years
        price = Decimal(chance.randrange(near * 80, near * 130)) / 100
        fee = Decimal(chance.choice((0, 0, 199, 990))) / 100

        if shares and what in STOCKS and chance.random() < 0.15:
            made.append(Booked(name, day, "dividend", depot, what, shares, price / 20))
        elif shares and chance.random() < 0.6:
            sold = shares if chance.random() < 0.3 else chance.randint(1, shares)
            held[depot, what.uuid] -= sold
            made.append(Booked(name, day, "sell", depot, what, sold, price, fee))
        else:
            bought = chance.randint(1, 60)
            held[depot, what.uuid] += bought
            made.append(Booked(name, day, "buy", depot, what, bought, price, fee))
    return made


class Reckoner:
    """First in, first out; the Vorabpauschale; and the losses, as section 20 (6) and section 43a (3) put it."""

    def __init__(self, bookings: List[Booked]):
        self.lots = defaultdict(list)
        # by bank, and by year: what is taxed, in the order in which it happened
        self.taxed = {bank: defaultdict(list) for bank in ("G1", "G2", "return")}
        self.lump_sums = defaultdict(Decimal)
        self.years: Dict[tuple, Decimal] = {}

        year = FIRST_YEAR
        for one in bookings:
            while year < one.day.year:
                self._end(year)
                year += 1
            self._book(one)
        while year < TODAY.year:
            self._end(year)
            year += 1
        for bank, years in self.taxed.items():
            self._set_off(bank, years)

    def _tell(self, depot, year, is_stock, amount, booked):
        self.taxed["return" if depot in ABROAD else depot][year].append((is_stock, amount, booked))

    def _book(self, one: Booked):
        lots = self.lots[one.depot, one.security.uuid]
        if one.kind == "buy":
            # shares, cost of one, day, and the Vorabpauschale of one
            lots.append([one.shares, (one.shares * one.price + one.fee) / one.shares, one.day, Decimal(0)])
            return
        if one.kind == "dividend":
            one.taxable = cents(one.shares * one.price)
        else:
            left, proceeds = one.shares, (one.shares * one.price - one.fee) / one.shares
            while left:
                taken = min(left, lots[0][0])
                one.taxable += taken * (proceeds - lots[0][1] - lots[0][3])
                lots[0][0] -= taken
                left -= taken
                if lots[0][0] == 0:
                    lots.pop(0)
            if one.security in FUNDS:
                one.taxable *= Decimal("0.7")
        self._tell(one.depot, one.day.year, one.kind == "sell" and one.security in STOCKS, one.taxable, one)

    def _end(self, year: int):
        """The Vorabpauschale for all shares that are held at the end of the year. It is taxed in the next one."""
        first, last = price_at(year, False), price_at(year, True)
        whole = min(first * Decimal("0.7") * Decimal(BASE_RATES[year]) / 100, last - first)
        if whole <= 0:
            return
        for (depot, name), lots in self.lots.items():
            if name.startswith("fund") and lots:
                amount = Decimal(0)
                for lot in lots:
                    months = 13 - lot[2].month if lot[2].year == year else 12
                    lot[3] += whole * months / 12
                    amount += lot[0] * whole * months / 12
                self.lump_sums["%d/%s/%s" % (year, depot, name)] = amount
                # before everything else of the next year
                self._tell(depot, year + 1, False, amount * Decimal("0.7"), None)

    def _set_off(self, bank: str, years):
        is_return = bank == "return"
        stock_pot = other_pot = Decimal(0)

        for year in range(FIRST_YEAR, TODAY.year + 1):
            told = years[year]
            if is_return:
                # it is made after the year: the losses come first
                told = [one for one in told if one[1] < 0] + [one for one in told if one[1] >= 0]
            stock = other = before = Decimal(0)
            after = (Decimal(0), stock_pot, other_pot)
            for is_stock, amount, booked in told:
                stock, other = (stock + amount, other) if is_stock else (stock, other + amount)
                after = self._year(stock, other, stock_pot, other_pot, is_return)
                if booked is not None:
                    booked.tax = cents((after[0] - before) * RATE)
                before = after[0]
            self.years[bank, year] = after
            _, stock_pot, other_pot = after

    @staticmethod
    def _year(stock, other, stock_pot, other_pot, is_return):
        """What is taxed of the gains of a year, and the losses that are left: on stocks, and all others."""
        if stock < 0:
            stock_pot, stock = stock_pot - stock, Decimal(0)
        if is_return and other < 0:
            used = min(stock, -other)
            stock, other = stock - used, other + used
        used = min(stock, stock_pot)
        stock, stock_pot = stock - used, stock_pot - used
        if other < 0:
            other_pot, other = other_pot - other, Decimal(0)
        used = min(stock + other, other_pot)
        return stock + other - used, stock_pot, other_pot - used


class Simulation:
    """A list of bookings, what was paid, and what is entered in the page."""

    def __init__(self, seed: int):
        chance = random.Random(seed)
        self.bookings = bookings_of(chance, seed)
        self.reckoner = Reckoner(self.bookings)
        self.events = [
            one for one in self.bookings if one.kind == "sell" or (one.kind == "dividend" and one.is_abroad)
        ]
        # a payment: day, amount (a refund is below zero)
        self.payments: Dict[str, tuple] = {}
        self._pay(chance)

        linked: Dict[str, Dict[str, Decimal]] = {one.id: one.payments for one in self.events if one.payments}
        self.entered = {
            "abroad": {name: True for name in ABROAD},
            "fundTypes": {**{stock.uuid: "company_share" for stock in STOCKS}, OTHER.uuid: "not_a_fund"},
            "taxTransactions": {event: list(parts) for event, parts in linked.items()},
            "taxAmounts": {
                event: {name: float(part) for name, part in parts.items()} for event, parts in linked.items()
            },
            "owedTaxes": {one.id: float(one.entered) for one in self.events if one.entered is not None},
        }
        # an amount of its own says no more than the payment does: it is for this sale only, and as a whole
        for name in self.payments:
            events = [event for event, parts in linked.items() if name in parts]
            if len(events) == 1 and linked[events[0]][name] == self.payments[name][1]:
                del self.entered["taxAmounts"][events[0]][name]

    def _add(self, day: date, amount: Decimal) -> str:
        name = "payment%d" % len(self.payments)
        self.payments[name] = (min(day, TODAY), amount)
        return name

    def _pay(self, chance: random.Random):
        for one in self.events:
            if chance.random() < 0.05:
                one.entered = cents(one.tax * Decimal(chance.choice(("0", "0.5", "1.5"))) + chance.randint(0, 3))

        for one in (one for one in self.events if not one.is_abroad):
            if one.owed > 0:
                # most banks take the right amount, some another one, and some none
                part = chance.choices(("1", "0.6", "0"), (90, 6, 4))[0]
                one.booked = cents(one.owed * Decimal(part))
                if one.booked and chance.random() < 0.1:
                    # with the tax return a part of it comes back
                    back = -cents(one.booked / 4)
                    one.payments[self._add(one.day + timedelta(days=300), back)] = back
            elif one.owed < 0 and chance.random() < 0.8:
                one.payments[self._add(one.day, one.owed)] = one.owed

        for one in (one for one in self.events if one.is_abroad and chance.random() < 0.3):
            one.foreign = cents(one.shares * one.price / 20)

        for year in range(FIRST_YEAR, TODAY.year):
            owing = [one for one in self.events if one.is_abroad and one.day.year == year and one.owed > 0]
            # one sale in several instalments, of which the last one can be missing
            for one in owing[:3]:
                parts = (one.owed - 2 * cents(one.owed / 3), cents(one.owed / 3), cents(one.owed / 3))
                for part in parts[: chance.choice((2, 3))]:
                    if part > 0:
                        one.payments[self._add(date(year + 1, 5, 2), part)] = part
            # all others in one or two payments for the whole tax return, with other taxes in them; or not yet
            count = chance.randint(0, 2) if year < TODAY.year - 1 else 0
            for number in range(count):
                parts = {one.id: cents(one.owed / count) for one in owing[3:]}
                total = sum(parts.values(), Decimal(0))
                if total > 0:
                    name = self._add(date(year + 1, 6 + number, 1), total + chance.randint(0, 500))
                    for one in owing[3:]:
                        one.payments[name] = parts[one.id]

    def file(self):
        """The same as Portfolio Performance hands it to the plugin."""
        kinds = {"buy": BUY, "sell": SELL, "dividend": Kind.DIVIDEND}
        transactions = []
        for one in self.bookings:
            gross = cents(one.shares * one.price)
            sign = 1 if one.kind == "buy" else -1
            transactions.append(
                booking(
                    kinds[one.kind],
                    one.day.isoformat(),
                    str(one.shares),
                    one.security,
                    None if one.kind == "dividend" else DEPOTS[one.depot],
                    amount=str(gross + sign * (one.fee + one.booked + one.foreign)),
                    fee=str(one.fee) if one.fee else None,
                    tax=str(one.booked + one.foreign) if one.booked + one.foreign else None,
                    uuid=one.id,
                    account=DEPOTS[one.depot].reference_account,
                )
            )
        for name, (day, amount) in self.payments.items():
            kind = Kind.TAX if amount > 0 else Kind.TAX_REFUND
            cash = DEPOTS["G1"].reference_account
            transactions.append(booking(kind, day.isoformat(), amount=str(abs(amount)), uuid=name, account=cash))
        transactions.sort(key=lambda transaction: transaction.date_time)
        return with_entries(document(transactions, TODAY.isoformat()), **self.entered)


@needs_engine
class SimulationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.simulations = [Simulation(seed) for seed in SEEDS]
        cls.files = [simulation.file() for simulation in cls.simulations]
        calls = []
        for file, simulation in zip(cls.files, cls.simulations):
            made = json.loads(json.dumps(page_data(calculate(file), file.file, file.gui)))
            calls.append(("ppTaxResults", "calculate", (made, simulation.entered)))
        cls.results = run(*calls)

    def each(self):
        return zip(self.simulations, self.results)

    def assert_about(self, found, expected, message=None, delta=0.011):
        """The page rounds each Vorabpauschale to cents, and a sum of binary figures may end beside the half cent."""
        self.assertAlmostEqual(found, float(expected), delta=delta, msg=message)

    def test_the_lists_are_long_and_have_every_case(self):
        for simulation, _ in self.each():
            self.assertGreater(len(simulation.bookings), 1000)
            self.assertGreater(len(simulation.events), 400)
            self.assertGreater(len(simulation.payments), 60)
            in_germany = Counter(one.status for one in simulation.events if not one.is_abroad)
            abroad = Counter(one.status for one in simulation.events if one.is_abroad)
            for statuses, least in (
                (in_germany, {"paid": 90, "nothing": 50, "differs": 5, "refund": 1, "open": 1}),
                (abroad, {"paid": 25, "nothing": 50, "pending": 10}),
            ):
                for status, count in least.items():
                    self.assertGreaterEqual(statuses[status], count, (status, statuses))
            self.assertGreater(sum(1 for one in simulation.events if one.status == "pending" and one.payments), 2)
            # several payments for one sale, and one payment for several sales
            self.assertGreater(max(len(one.payments) for one in simulation.events), 1)
            parts = Counter(name for one in simulation.events for name in one.payments)
            self.assertGreater(max(parts.values()), 5)

    def test_every_vorabpauschale(self):
        for simulation, results in self.each():
            rows = [row for row in results["rows"] if row["lumpSum"] and not row["isPreliminary"]]
            found = {row["id"]: row["lumpSum"] for row in rows}
            self.assertEqual(set(found), set(simulation.reckoner.lump_sums))
            for name, amount in simulation.reckoner.lump_sums.items():
                self.assert_about(found[name], amount, name)

    def test_the_tax_on_every_sale_and_on_every_dividend_abroad(self):
        for simulation, results in self.each():
            found = {event["id"]: event for event in results["events"]}
            self.assertEqual(set(found), {one.id for one in simulation.events})
            for one in simulation.events:
                self.assert_about(found[one.id]["taxable"], one.taxable, one.id)
                self.assert_about(found[one.id]["calculated"], one.tax, one.id, delta=0.021)

    def test_the_losses_of_every_year(self):
        for simulation, results in self.each():
            banks = {bank["portfolio"] or "return": bank for bank in results["banks"]}
            for (bank, year), after in simulation.reckoner.years.items():
                (found,) = [one for one in banks[bank]["years"] if one["year"] == year]
                for name, amount in zip(("taxed", "company", "other"), after):
                    self.assert_about(found[name], amount, (bank, year, name), delta=0.05)

    def test_what_was_paid_and_how_it_stands(self):
        for simulation, results in self.each():
            found = {event["id"]: event for event in results["events"]}
            for one in simulation.events:
                event = found[one.id]
                self.assertEqual(event["status"], one.status, one.id)
                self.assert_about(event["paid"], one.paid, one.id)
                self.assert_about(event["open"], one.open, one.id, delta=0.021)
                self.assertEqual({part["payment"] for part in event["payments"]}, set(one.payments), one.id)

            # what is left of each payment
            for name, (_, amount) in simulation.payments.items():
                used = sum((one.payments.get(name, Decimal(0)) for one in simulation.events), Decimal(0))
                self.assert_about(results["payments"][name]["left"], amount - used, name)

    def test_the_totals_of_every_year_and_of_its_tax_return(self):
        for simulation, results in self.each():
            for name_of, totals, events in (
                ("events/%d", results["eventYears"], simulation.events),
                ("return/%d", results["returns"], [one for one in simulation.events if one.is_abroad]),
            ):
                by_year = defaultdict(list)
                for one in events:
                    by_year[one.day.year].append(one)
                self.assertEqual(set(totals), {name_of % year for year in by_year})
                for year, of_year in by_year.items():
                    for name, total in (
                        ("taxable", sum(one.taxable for one in of_year)),
                        ("tax", sum(one.owed for one in of_year)),
                        ("paid", sum(one.paid for one in of_year)),
                        # without what is to come back
                        ("open", sum(max(one.open, 0) for one in of_year)),
                    ):
                        self.assert_about(totals[name_of % year][name], total, (year, name), delta=0.01 * len(of_year))

    def test_what_needs_attention(self):
        for simulation, results in self.each():
            expected = Counter(
                one.day.year
                for one in simulation.events
                if one.status in ("open", "differs") or (one.status == "pending" and one.day.year < TODAY.year)
            )
            found = {one["year"]: one["count"] for one in results["findings"] if one["kind"] == "events"}
            self.assertEqual(found, dict(expected))
            marked = {name: total["attention"] for name, total in results["eventYears"].items() if total["attention"]}
            self.assertEqual(marked, {"events/%d" % year: count for year, count in expected.items()})
            # nothing that was entered belongs to nothing, and no payment is assigned twice
            self.assertEqual({one["kind"] for one in results["findings"]} & {"gone", "moreThanPaid", "noGain"}, set())

    def test_the_page_has_a_line_for_each(self):
        (simulation, file) = (self.simulations[0], self.files[0])
        shown = tab_of(render(file), "Tax Payments")
        lines = {name for name, figure in figures_of(shown) if figure == "taxable"}
        self.assertLessEqual({one.id for one in simulation.events}, lines)


if __name__ == "__main__":
    unittest.main()
