"""What is chosen in the page: the asset and where the axes start. Also what ``page.js`` needs to know."""

from decimal import Decimal
from typing import Sequence

from parse import FileInfo, Format
from render import Formatter, Markup, element, fields, json_block, select

from calculating import Asset

from . import labels

# ids of the list, of the checkbox and of the element with the data
CHOICE_ID = "nw-in-fiat-and-assets-choice"
ZERO_ID = "nw-in-fiat-and-assets-zero"
DATA_ID = "nw-in-fiat-and-assets-data"


def asset_choice(assets: Sequence[Asset]) -> Markup:
    choice = select([(asset.uuid, asset.name) for asset in assets], id=CHOICE_ID)
    # filled by page.js
    prices = element("span", data_asset="prices")

    # page.js checks it if it was checked the last time
    zero = element("input", type="checkbox", id=ZERO_ID)

    return fields(
        [(CHOICE_ID, labels.ASSET, choice, prices), (ZERO_ID, labels.START_AT_ZERO, zero, labels.START_AT_ZERO_HINT)]
    )


def asset_data(assets: Sequence[Asset], file: FileInfo, number_format: Format) -> Markup:
    formatter = Formatter(number_format)

    return json_block(
        {
            # the choice is kept per file of Portfolio Performance
            "file": file.path or file.label,
            "format": {
                "decimalSeparator": number_format.decimal_separator,
                "groupingSeparator": number_format.grouping_separator,
            },
            "assets": {
                asset.uuid: {
                    "series": labels.IN_ASSET % asset.name,
                    "remark": labels.PRICES % (formatter.date(asset.first_price), formatter.date(asset.last_price)),
                    "start": asset.start,
                    "prices": [_short(price) for price in asset.prices],
                }
                for asset in assets
            },
        },
        id=DATA_ID,
    )


def _short(price: Decimal) -> float:
    """Eight digits are more than a chart can show, and every further one makes the page larger."""
    return float("%.8g" % price)
