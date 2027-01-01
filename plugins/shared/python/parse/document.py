"""Reads the document Portfolio Performance writes to the plugin's stdin."""

import json
import re
import sys
from decimal import Decimal
from typing import Any, Mapping, Optional, Sequence, TextIO, Tuple

from .errors import UnsupportedInput
from .model import (
    Account,
    Document,
    ExchangeRates,
    FileInfo,
    Format,
    Gui,
    Portfolio,
    Quote,
    ReportingPeriod,
    Security,
    StatedPosition,
    StatementOfAssets,
)
from .transactions import parse_transactions
from .values import to_date, to_datetime, to_decimal

# the version of the input that is read here
SUPPORTED_API_VERSION = "0.1.0"

# a version as Portfolio Performance reads it, see VersionNumber.java: no number has a leading zero or over six digits
_VERSION = re.compile(r"(0|[1-9][0-9]{0,5})[.](0|[1-9][0-9]{0,5})[.](0|[1-9][0-9]{0,5})")

# the sections read here; a plugin that reads a further one looks into Document.errors itself
SECTIONS = ("securities", "accounts", "portfolios", "transactions", "exchangeRates", "statementOfAssets")


def read_document(stream: Optional[TextIO] = None) -> Document:
    """Reads and parses the document, by default from stdin."""
    text = (stream or sys.stdin).read()

    try:
        # amounts must stay exact, so no binary floats
        raw = json.loads(text, parse_float=Decimal)
    except json.JSONDecodeError as error:
        raise UnsupportedInput("The input is not JSON: %s" % error) from error

    return parse_document(raw)


def parse_document(raw: Mapping[str, Any]) -> Document:
    version = raw.get("apiVersion") if isinstance(raw, dict) else None
    _must_fit(version)

    errors = tuple((e.get("section", ""), e.get("message", "")) for e in raw.get("errors", []))
    _stop_if_incomplete(errors)

    securities = {item["uuid"]: _security(item) for item in raw.get("securities", [])}
    accounts = {item["uuid"]: _account(item) for item in raw.get("accounts", [])}
    portfolios = {
        item["uuid"]: _portfolio(item, accounts) for item in raw.get("portfolios", [])
    }

    return Document(
        api_version=version,
        generated_at=to_datetime(raw["generatedAt"]),
        gui=_gui(raw["gui"]),
        file=_file(raw["file"]),
        securities=tuple(securities.values()),
        accounts=tuple(accounts.values()),
        portfolios=tuple(portfolios.values()),
        transactions=parse_transactions(raw, securities, accounts, portfolios),
        exchange_rates=tuple(_exchange_rates(item) for item in raw.get("exchangeRates", [])),
        errors=errors,
        plugin_state=raw.get("pluginState"),
        statement_of_assets=_statement_of_assets(raw.get("statementOfAssets"), securities, portfolios),
        raw=raw,
    )


def _must_fit(version: Any) -> None:
    """Portfolio Performance checks this before it runs a plugin, but not for an input that was saved."""
    given, needed = _numbers(version), _numbers(SUPPORTED_API_VERSION)
    # the first number stands for what was changed or removed, the others for what was added or corrected
    if given is None or given[0] != needed[0] or given < needed:
        raise UnsupportedInput(
            "The input has apiVersion %s, but apiVersion %s is needed. If the input was saved to a file, save it again."
            % (version, SUPPORTED_API_VERSION)
        )


def _numbers(version: Any) -> Optional[Tuple[int, ...]]:
    """The three numbers of a version such as "0.1.0"; None if it is no version."""
    match = _VERSION.fullmatch(version) if isinstance(version, str) else None
    return tuple(int(number) for number in match.groups()) if match else None


def _stop_if_incomplete(errors: Sequence[Tuple[str, str]]) -> None:
    """Without a section that was asked for, a plugin would show too little and nobody would notice."""
    failed = ["%s (%s)" % (section, message) for section, message in errors if section in SECTIONS]
    if failed:
        raise UnsupportedInput(
            "Portfolio Performance could not build a part of the input: %s. "
            "This can happen while something is changed in the file: open the plugin again." % ", ".join(failed)
        )


def _security(item: Mapping[str, Any]) -> Security:
    return Security(
        uuid=item["uuid"],
        name=item.get("name") or "",
        currency=item.get("currency"),
        isin=item.get("isin") or None,
        wkn=item.get("wkn") or None,
        ticker=item.get("tickerSymbol") or None,
        retired=bool(item.get("retired")),
        prices=_quotes(item.get("prices", [])),
        latest=_latest(item.get("latest")),
    )


def _latest(item: Optional[Mapping[str, Any]]) -> Optional[Quote]:
    # a price without a date belongs to no day
    if item is None or item.get("date") is None:
        return None
    return Quote(date=to_date(item["date"]), value=to_decimal(item["value"]))


def _statement_of_assets(
    item: Optional[Mapping[str, Any]], securities: Mapping[str, Security], portfolios: Mapping[str, Portfolio]
) -> Optional[StatementOfAssets]:
    if item is None:
        return None

    positions = []
    for portfolio in item.get("portfolios", []):
        for position in portfolio.get("positions", []):
            # without the sections "portfolios" and "securities" there is nothing to refer to
            if portfolio["uuid"] in portfolios and position["security"] in securities:
                positions.append(
                    StatedPosition(
                        portfolio=portfolios[portfolio["uuid"]],
                        security=securities[position["security"]],
                        shares=to_decimal(position["shares"]),
                    )
                )

    return StatementOfAssets(date=to_date(item["date"]), positions=tuple(positions))


def _exchange_rates(item: Mapping[str, Any]) -> ExchangeRates:
    return ExchangeRates(base=item["base"], term=item["term"], rates=_quotes(item.get("rates", [])))


def _quotes(pairs: Sequence[Sequence[Any]]) -> Tuple[Quote, ...]:
    """``[["2024-01-02", 58.5], ...]``, in any order."""
    quotes = [Quote(date=to_date(day), value=to_decimal(value)) for day, value in pairs]
    return tuple(sorted(quotes, key=lambda quote: quote.date))


def _account(item: Mapping[str, Any]) -> Account:
    return Account(
        uuid=item["uuid"],
        name=item.get("name") or "",
        currency=item["currency"],
        retired=bool(item.get("retired")),
    )


def _portfolio(item: Mapping[str, Any], accounts: Mapping[str, Account]) -> Portfolio:
    return Portfolio(
        uuid=item["uuid"],
        name=item.get("name") or "",
        retired=bool(item.get("retired")),
        reference_account=accounts.get(item.get("referenceAccount")),
    )


def _reporting_period(item: Mapping[str, Any]) -> ReportingPeriod:
    return ReportingPeriod(
        code=item["code"],
        label=item["label"],
        start=to_date(item["start"]),
        end=to_date(item["end"]),
    )


def _gui(item: Mapping[str, Any]) -> Gui:
    return Gui(
        locale=item.get("locale") or "en",
        format=_format(item["format"]),
        theme=item.get("theme") or "light",
        colors=dict(item.get("colors") or {}),
        today=to_date(item["today"]),
        reporting_period=_reporting_period(item["reportingPeriod"]),
        reporting_periods=tuple(_reporting_period(p) for p in item.get("reportingPeriods", [])),
    )


def _format(item: Mapping[str, Any]) -> Format:
    return Format(
        decimal_separator=item["decimalSeparator"],
        grouping_separator=item["groupingSeparator"],
        date_pattern=item["datePattern"],
    )


def _file(item: Mapping[str, Any]) -> FileInfo:
    return FileInfo(
        label=item.get("label") or "",
        path=item.get("path"),
        base_currency=item["baseCurrency"],
    )
