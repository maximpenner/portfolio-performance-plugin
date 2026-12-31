"""What a page with the net worth of each day has to say about it before it shows it."""

from datetime import date
from typing import List, Optional, Sequence

from .elements import notice
from .markup import Markup

NO_TRANSACTIONS = "The file has no transactions, so there is no net worth to show."
LEFT_OUT = (
    "The first transaction is from the year %d. Only the last 100 years are shown. Please check whether its date "
    "is right."
)
NOT_COUNTED = "Not counted, because Portfolio Performance has no exchange rate for them: %s."


def net_worth_notices(
    days: Sequence[date], left_out_since: Optional[date], not_counted: Sequence[str]
) -> List[Markup]:
    """Nothing in most files.

    :param days: those that are shown; none if the file has no transaction
    :param left_out_since: the day of the first transaction, if the days do not go back to it
    :param not_counted: the names of what is not in the net worth
    """
    if not days:
        return [notice(NO_TRANSACTIONS)]

    notices = []
    if left_out_since is not None:
        notices.append(notice(LEFT_OUT % left_out_since.year, kind="warning"))
    if not_counted:
        notices.append(notice(NOT_COUNTED % ", ".join(not_counted), kind="warning"))
    return notices
