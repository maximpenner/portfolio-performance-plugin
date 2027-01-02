"""The data the scripts of the page work with.

What is calculated in the page starts from here: ``results.js`` in
``calculating`` takes it as it is made here. Figures are numbers, because the
page calculates with binary ones anyway. What is only shown is text already,
written the way Portfolio Performance writes it.
"""

from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from calculate import Currencies
from parse import Account, FileInfo, Gui, Portfolio, Security, Transaction
from render import Formatter
from render import transaction_cells as cells

from calculating import HeldPosition, Results
from calculating.income import Income
from calculating.listing import accounts_by_name
from calculating.lots import Lot, YearHeld
from calculating.lump_sum import Row, row_id, rules
from calculating.payments import Assignment, Payment
from calculating.sales import PastSale
from calculating.tranches import Arrival, Departure
from parsing import file_key

from . import labels
from .figures import PRICE_DECIMALS
from .history import history_lines


def page_data(results: Results, file: FileInfo, gui: Gui) -> Dict[str, Any]:
    formatter = Formatter(gui.format)
    rows = results.lump_sum.rows
    places = {row.id: place for place, row in enumerate(rows)}

    return {
        # what is entered is kept per file of Portfolio Performance
        "file": file_key(file),
        "missing": labels.MISSING,
        "format": {
            "decimalSeparator": gui.format.decimal_separator,
            "groupingSeparator": gui.format.grouping_separator,
        },
        "currency": results.currencies.base_currency,
        "day": gui.today.isoformat(),
        # the running one: it has no Vorabpauschale that counts yet
        "year": gui.today.year,
        # until others are entered; the surcharge is a part of the flat tax
        "taxRates": {"flatTax": float(rules.FLAT_TAX), "surcharge": float(rules.SOLIDARITY_SURCHARGE)},
        # what a security can be
        "types": {
            fund_type.value: {
                "name": labels.FUND_TYPE_LABELS[fund_type],
                # null: no fund, and so no Vorabpauschale
                "taxFree": _number(rules.PARTIAL_EXEMPTIONS.get(fund_type)),
                "isCompanyShare": fund_type is rules.FundType.COMPANY_SHARE,
            }
            for fund_type in rules.FundType
        },
        # of a security for which none was chosen
        "defaultType": rules.DEFAULT_FUND_TYPE.value,
        "names": _names(results),
        # the uuids of all accounts in the order in which they are listed: "rows" are in the one of the file
        "accountOrder": [account.uuid for account in accounts_by_name([*results.accounts, *_cash_accounts(results)])],
        "rows": [_row(row, formatter) for row in rows],
        "payments": [_payment(payment, formatter) for payment in results.payments],
        "positions": [_position(position, places, results.currencies, formatter) for position in results.positions],
        "sales": [_sale(sale, places, formatter) for sale in results.sales],
        "income": [_income(income, formatter) for income in results.income],
        # from which year on each securities account sets off losses
        "firstYears": results.first_years,
        # the uuids of all transactions that brought, took or moved shares
        "booked": [step.transaction.uuid for step in results.booking.steps],
        "arrivals": [_arrival(arrival, formatter) for arrival in results.arrivals],
        "departures": [_departure(departure) for departure in results.departures],
        "texts": labels.PAGE_TEXTS,
    }


def position_id(portfolio: Portfolio, security: Security) -> str:
    """Names a security in a securities account."""
    return "%s/%s" % (portfolio.uuid, security.uuid)


def lot_id(position: HeldPosition, number: int) -> str:
    """Names a line of the tab "Tranches".

    :param number: its place in the order of sale, from 1
    """
    return "%s/%d" % (position_id(position.portfolio, position.security), number)


def _names(results: Results) -> Dict[str, str]:
    """Of the securities accounts, the securities and the cash accounts with payments, by their uuid."""
    named: List[Any] = [*results.accounts, *results.securities, *_cash_accounts(results)]
    return {entry.uuid: entry.name for entry in named}


def _cash_accounts(results: Results) -> List[Account]:
    """Those with payments, each one once."""
    accounts = [payment.transaction.account for payment in results.payments if payment.transaction.account]
    return list({account.uuid: account for account in accounts}.values())


def _row(row: Row, formatter: Formatter) -> Dict[str, Any]:
    received = rules.received_on(row.year)

    return {
        "id": row.id,
        # of the base rate, of the virtual gain, and in which the tax is paid with the tax return
        "year": row.year,
        "receivedIn": received.year,
        "returnPaidIn": rules.return_paid_in(row.year),
        # of the virtual gain
        "day": received.isoformat(),
        "date": formatter.date(received),
        "portfolio": row.portfolio.uuid,
        "security": row.security.uuid,
        "countedShares": float(row.counted_shares),
        # not rounded; null if it cannot be calculated
        "lumpSum": _number(row.lump_sum),
        "isPreliminary": row.is_preliminary,
    }


def _payment(payment: Payment, formatter: Formatter) -> Dict[str, Any]:
    transaction = payment.transaction

    return {
        "id": transaction.uuid,
        "reference": payment.reference,
        "amount": _number(payment.amount),
        "isTax": payment.is_tax,
        # null: none was booked with it
        "security": transaction.security.uuid if transaction.security else None,
        # the cash account it was booked in; null: the file does not have it
        "account": transaction.account.uuid if transaction.account else None,
        "assignment": _assignment(payment.assignment),
        # null: the same as in Germany
        "assignmentAbroad": (
            None if payment.assignment_abroad == payment.assignment else _assignment(payment.assignment_abroad)
        ),
        "date": formatter.date(transaction.date),
        "kind": cells.kind(transaction),
        "subject": cells.subject(transaction),
        "money": cells.money(transaction.amount, formatter),
        "details": cells.details(transaction, payment.fees, payment.taxes, payment.reference, formatter),
    }


def _assignment(assignment: Optional[Assignment]) -> Optional[Dict[str, Any]]:
    if assignment is None:
        return None
    return {
        "isNamed": assignment.is_named,
        "isInTime": assignment.is_in_time,
        "year": assignment.year,
        "rows": [row.id for row in assignment.rows],
        "obstacle": assignment.obstacle.value if assignment.obstacle else None,
    }


def _position(
    position: HeldPosition, places: Mapping[str, int], currencies: Currencies, formatter: Formatter
) -> Dict[str, Any]:
    security = position.security
    last = security.last_price
    rate = currencies.rate(security.currency, currencies.base_currency)

    return {
        "id": position_id(position.portfolio, security),
        "portfolio": position.portfolio.uuid,
        "security": security.uuid,
        # of one share now, in the currency of the file; null without a price or an exchange rate
        "price": None if last is None or rate is None else float(last.value * rate),
        # the same as it is quoted, for the Sale Optimizer
        "lastPrice": None if last is None else float(last.value),
        "priceCurrency": security.currency,
        "rate": _number(rate),
        "lots": [_held_lot(lot, security, places, formatter) for lot in position.lots],
    }


def _lot(lot: Lot, security: Security, places: Mapping[str, int]) -> Dict[str, Any]:
    """What a sale of the shares depends on."""
    return {
        "shares": float(lot.shares),
        # of one share, in the currency of the file
        "cost": _number(lot.cost),
        "earlier": float(lot.earlier_lump_sums),
        "years": [_year(held, security, places) for held in lot.years],
    }


def _held_lot(lot: Lot, security: Security, places: Mapping[str, int], formatter: Formatter) -> Dict[str, Any]:
    tranche = lot.tranche

    return {
        **_lot(lot, security, places),
        "acquired": formatter.date(tranche.acquired),
        # it does not count yet; null for shares that are only bought in a later year
        "running": _year(lot.running, security, places) if lot.running else None,
        "underWay": list(lot.years_under_way),
        "isOld": lot.is_from_before_2018,
        # as it was paid, without fees and taxes
        "price": (
            labels.MISSING
            if tranche.price is None
            else "%s %s" % (formatter.number(tranche.price, PRICE_DECIMALS), tranche.currency)
        ),
        "origin": labels.ORIGIN_LABELS[tranche.origin],
        "history": history_lines(tranche, formatter),
    }


def _year(held: YearHeld, security: Security, places: Mapping[str, int]) -> List[int]:
    """The place of the row, and the months of the year that count."""
    return [places[row_id(held.year, held.portfolio, security)], held.months]


def _event(transaction: Transaction, formatter: Formatter) -> Dict[str, Any]:
    """What a sale and an income have in common."""
    return {
        "id": transaction.uuid,
        "year": transaction.date.year,
        "day": transaction.date.isoformat(),
        "date": formatter.date(transaction.date),
        "kind": cells.kind(transaction),
    }


def _sale(sale: PastSale, places: Mapping[str, int], formatter: Formatter) -> Dict[str, Any]:
    transaction = sale.transaction

    return {
        **_event(transaction, formatter),
        "portfolio": transaction.portfolio.uuid,
        "security": transaction.security.uuid,
        # of one share, in the currency of the file
        "proceeds": _number(sale.proceeds),
        # the tax the bank took with it, in the currency of the file
        "booked": _number(sale.taxes),
        "isCovered": sale.is_covered,
        "lots": [_lot(lot, transaction.security, places) for lot in sale.lots],
    }


def _income(income: Income, formatter: Formatter) -> Dict[str, Any]:
    transaction = income.transaction

    return {
        **_event(transaction, formatter),
        "portfolio": income.portfolio.uuid,
        # null: interest
        "security": transaction.security.uuid if transaction.security else None,
        "amount": _number(income.amount),
        # the tax the bank took with it, in the currency of the file
        "booked": _number(income.taxes),
    }


def _arrival(arrival: Arrival, formatter: Formatter) -> Dict[str, Any]:
    transaction: Transaction = arrival.transaction
    return {
        "id": transaction.uuid,
        "date": formatter.date(transaction.date),
        "portfolio": transaction.portfolio.uuid,
        "security": transaction.security.uuid,
        # the outbound deliveries its shares can have come from
        "sources": [source.uuid for source in arrival.sources],
        "isLikelyMoved": arrival.likely_source is not None,
    }


def _departure(departure: Departure) -> Dict[str, Any]:
    return {
        "id": departure.transaction.uuid,
        # the transactions that had brought the shares it could take
        "choices": [choice.acquisition.uuid for choice in departure.choices],
    }


def _number(value: Optional[Decimal]) -> Optional[float]:
    return None if value is None else float(value)
