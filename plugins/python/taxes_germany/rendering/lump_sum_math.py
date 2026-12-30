"""The calculation of a security in a securities account for one year, written out step by step.

Each step is a row: what is calculated and by which rule, the rule with the
figures of the year, and the result. The last two steps depend on what is
entered in the page: its scripts fill their figures.
"""

from decimal import Decimal
from typing import Any, List, Optional

from render import Column, Formatter, Markup, element, heading, markup, table

from calculating.lump_sum import PerShare, Row, rules

from . import labels
from .figures import PRICE_DECIMALS, figure, scrolling, tax_free_part, tax_rate, with_currency


def lump_sum_math(row: Row, currency: str, formatter: Formatter) -> Markup:
    columns = [Column(labels.MATH_STEP), Column(labels.MATH_FIGURES), Column(labels.MATH_RESULT, numeric=True)]
    steps = _per_share_steps(row.per_share, formatter) + _all_shares_steps(row, currency, formatter)

    return markup(heading(labels.MATH_HEADING, 3), scrolling(table(columns, steps)))


def _step(name: str, rule: str, figures: Any, result: Any) -> List[Any]:
    """
    :param rule: in words, below the name; for a step that cannot be calculated: why not
    """
    return [markup(name, element("div", rule, class_="pp-muted")), figures, result]


def _per_share_steps(per_share: PerShare, formatter: Formatter) -> List[List[Any]]:
    steps: List[List[Any]] = []

    def number(value: Optional[Decimal]) -> str:
        return labels.MISSING if value is None else formatter.number(value, PRICE_DECIMALS)

    if per_share.base_income is not None:
        steps.append(
            _step(
                labels.BASE_INCOME,
                labels.RULE_BASE_INCOME,
                "%s \u00d7 %s \u00d7 %s"
                % (
                    number(per_share.first_price),
                    formatter.percent(rules.BASE_INCOME_SHARE, 0),
                    formatter.percent(per_share.base_rate),
                ),
                number(per_share.base_income),
            )
        )

    if per_share.gain is None:
        # a figure is missing, or the base rate rules a Vorabpauschale out
        steps.append(
            _step(labels.LUMP_SUM_PER_SHARE, labels.REASON_LABELS[per_share.reason], "", number(per_share.lump_sum))
        )
        return steps

    steps.append(
        _step(
            labels.GAIN_PER_SHARE,
            labels.RULE_GAIN,
            "%s \u2212 %s + %s"
            % (number(per_share.last_price), number(per_share.first_price), number(per_share.distributions)),
            number(per_share.gain),
        )
    )
    steps.append(
        _step(
            labels.LUMP_SUM_PER_SHARE,
            labels.RULE_LUMP_SUM_PER_SHARE,
            "max(0; min(%s; %s) \u2212 %s)"
            % (number(per_share.base_income), number(per_share.gain), number(per_share.distributions)),
            number(per_share.lump_sum),
        )
    )
    return steps


def _all_shares_steps(row: Row, currency: str, formatter: Formatter) -> List[List[Any]]:
    steps: List[List[Any]] = []

    if row.lump_sum is not None:
        steps.append(
            _step(
                with_currency(labels.LUMP_SUM, currency),
                labels.RULE_LUMP_SUM,
                " + ".join(
                    "%s \u00d7 %s \u00d7 %d/%d"
                    % (
                        formatter.number(row.per_share.lump_sum, PRICE_DECIMALS),
                        formatter.shares(held.shares),
                        held.months,
                        rules.MONTHS,
                    )
                    for held in row.by_months
                ),
                formatter.number(row.lump_sum),
            )
        )

    steps.append(
        _step(
            labels.TAXABLE,
            labels.RULE_TAXABLE,
            markup(figure(row.id, "lumpSum"), " \u00d7 (100 % \u2212 ", tax_free_part(row.security), ")"),
            figure(row.id, "taxable"),
        )
    )
    steps.append(
        _step(
            labels.TAX,
            labels.RULE_TAX,
            markup(
                "(",
                figure(row.id, "taxable"),
                " \u2212 ",
                figure(row.id, "losses"),
                " \u2212 ",
                figure(row.id, "exempted"),
                ") \u00d7 ",
                tax_rate(),
            ),
            figure(row.id, "tax"),
        )
    )
    return steps
