"""The order in which a page lists accounts, securities, and what the securities accounts hold.

Accounts are listed by name. Where the order changes a figure, the one of the
file counts: another name must not change a tax.
"""

import unicodedata
from typing import Iterable, List, Sequence, Tuple, TypeVar, Union

from parse import Account, Portfolio, Security

# anything with the fields "portfolio" and "security"
Item = TypeVar("Item")
AnyAccount = TypeVar("AnyAccount", bound=Union[Account, Portfolio])


def accounts_by_name(accounts: Iterable[AnyAccount]) -> Tuple[AnyAccount, ...]:
    """Capitals and accents make no difference. Those with the same name stay in their order."""

    def key(account: AnyAccount) -> str:
        parts = unicodedata.normalize("NFKD", account.name.casefold())
        return "".join(part for part in parts if not unicodedata.combining(part))

    return tuple(sorted(accounts, key=key))


def in_listing_order(items: Iterable[Item], portfolios: Sequence[Portfolio]) -> List[Item]:
    """By securities account, then by the name of the security.

    :param portfolios: the securities accounts in the order that is wanted
    """
    places = {portfolio.uuid: place for place, portfolio in enumerate(portfolios)}

    def key(item):
        portfolio, security = item.portfolio, item.security
        return (places.get(portfolio.uuid, len(places)), portfolio.uuid, security.name.lower(), security.uuid)

    return sorted(items, key=key)


def securities_by_name(items: Iterable[Item]) -> Tuple[Security, ...]:
    """The securities of these items, each one once."""
    securities = {item.security.uuid: item.security for item in items}
    return tuple(sorted(securities.values(), key=lambda security: (security.name.lower(), security.uuid)))
