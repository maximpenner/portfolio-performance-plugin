"""The order in which a page lists securities, and what the securities accounts hold."""

from typing import Iterable, List, Sequence, Tuple, TypeVar

from parse import Portfolio, Security

# anything with the fields "portfolio" and "security"
Item = TypeVar("Item")


def in_listing_order(items: Iterable[Item], portfolios: Sequence[Portfolio]) -> List[Item]:
    """By securities account, then by the name of the security.

    :param portfolios: the securities accounts in the order of the file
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
