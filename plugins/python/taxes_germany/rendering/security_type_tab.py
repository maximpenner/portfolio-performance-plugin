"""The tab "Security Type": what each security is, because that decides how much of its gains is free of tax."""

from parse import Security
from render import Column, Formatter, Markup, markup, notice, paragraph, select, table

from calculating import Results
from calculating.lump_sum import rules

from . import labels
from .figures import scrolling, words


def security_type_tab(results: Results, formatter: Formatter) -> Markup:
    if not results.booking.steps:
        return notice(labels.NO_TRANSACTIONS)

    return markup(
        paragraph(labels.SECURITY_TYPE_INTRODUCTION, muted=True),
        scrolling(
            table(
                [Column(labels.SECURITY), Column(labels.FUND_TYPE)],
                [[words(security.name), _types(security, formatter)] for security in results.securities],
            )
        ),
    )


def _types(security: Security, formatter: Formatter) -> Markup:
    return select(
        # the first one is picked until the script shows what is entered
        [(fund_type.value, _label(fund_type, formatter)) for fund_type in rules.FundType],
        data_tax_type=security.uuid,
        aria_label="%s: %s" % (labels.FUND_TYPE, security.name),
    )


def _label(fund_type: rules.FundType, formatter: Formatter) -> str:
    """Its name, with its tax-free part."""
    exemption = rules.PARTIAL_EXEMPTIONS.get(fund_type)
    detail = labels.NO_LUMP_SUM if exemption is None else labels.TAX_FREE % formatter.percent(exemption, 0)
    return "%s (%s)" % (labels.FUND_TYPE_LABELS[fund_type], detail)
