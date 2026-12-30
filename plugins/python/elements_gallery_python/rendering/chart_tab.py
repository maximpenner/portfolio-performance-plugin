"""Tab "Charts": line, bar, pie and doughnut."""

from decimal import Decimal
from typing import Sequence

from render import ChartAxis, ChartLine, ChartMark, ChartPlace, ChartSeries, Markup, chart

from .example import example, tab

_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_YEARS = (2020, 2021, 2022, 2023, 2024)

_HEIGHT = 260

_REMARK = (
    "Hover over the chart for the values. The button below it shows the same figures as a table. "
    "Dragging with the left mouse button zooms in, with the middle one it moves, and a right click shows all again. "
    "The colors of the series are picked by the element, in a fixed order."
)


def _decimals(*values: str) -> Sequence[Decimal]:
    return [Decimal(value) for value in values]


def chart_tab(number_format) -> Markup:
    """
    :param number_format: how the user's language writes numbers, ``Document.gui.format``
    """

    def draw(kind: str, categories: Sequence, series: Sequence[ChartSeries], **options) -> Markup:
        return chart(
            kind, categories, series, unit="EUR", number_format=number_format, height=_HEIGHT, **options
        )

    portfolio = ChartSeries(
        "Portfolio",
        _decimals(
            "10000", "10350", "10120", "10800", "11240", "11010",
            "11630", "12050", "11780", "12400", "12910", "13260",
        ),
    )
    benchmark = ChartSeries(
        "Benchmark",
        _decimals(
            "10000", "10210", "10090", "10480", "10760", "10690",
            "11020", "11310", "11200", "11540", "11870", "12080",
        ),
    )
    shares = ChartSeries(
        "Shares (right axis)",
        _decimals("52.1", "53", "53", "55.4", "57.9", "57.9", "58.8", "60.2", "60.2", "62.5", "63.1", "64"),
        on_right=True,
    )
    dividends = ChartSeries("Dividends", _decimals("310.5", "365", "402.25", "455.8", "520"))
    interest = ChartSeries("Interest", _decimals("12", "4.5", "9.75", "88.4", "131.2"))
    fees = ChartSeries("Fees", _decimals("45", "38.5", "52", "41", "36.9"))

    allocation = ChartSeries("Value", _decimals("42500", "18300", "9800", "6400", "3000"))
    kinds = ("Equity funds", "Bond funds", "Shares", "Cash", "Commodities")

    # what the two axes show; the element adds the unit to the one of the values
    by_month = {"x_label": "Month", "y_label": "Value"}
    by_year = {"x_label": "Year", "y_label": "Amount"}

    return tab(
        example(
            "Line",
            draw("line", _MONTHS, [portfolio, benchmark], title="Value during the year", **by_month),
            _REMARK + " Each axis says what it shows, and in which unit.",
        ),
        example(
            "Line with a wash of color",
            draw("line", _MONTHS, [portfolio], title="Value during the year", filled=True, **by_month),
            "A single series needs no legend: the title says what is drawn.",
        ),
        example(
            "Line with marks",
            draw(
                "line",
                _MONTHS,
                [portfolio, benchmark],
                title="Value during the year",
                marks=[ChartMark(0, 4, "Highest value before the summer"), ChartMark(1, 7.5, "Between two months")],
                **by_month,
            ),
            "An arrow points at a point of a line. The element puts the text where it covers no line.",
        ),
        example(
            "Line with distances",
            draw(
                "line",
                _MONTHS,
                [portfolio],
                title="Value during the year",
                lines=[
                    ChartLine(
                        ChartPlace(4, Decimal(11240)), ChartPlace(5.6, Decimal(11240)), "Until it was reached again",
                        arrow="both",
                    ),
                    ChartLine(ChartPlace(7, Decimal(12050)), ChartPlace(8, Decimal(12050)), dashed=True),
                    ChartLine(
                        ChartPlace(8, Decimal(12050)), ChartPlace(8, Decimal(11780)), "A fall of 270 EUR", arrow="end"
                    ),
                ],
                **by_month,
            ),
            "Straight lines between two places, for how long or how far down something was. If the text finds no room "
            "next to its line, it stands further away, with an arrow.",
        ),
        example(
            "Line with an axis on the right",
            draw(
                "line",
                _MONTHS,
                [portfolio, shares],
                title="Value and number of shares",
                right_axis=ChartAxis("Shares held", decimals=1),
                **by_month,
            ),
            "For two measures of different size. The right axis reaches from the lowest to the highest value "
            "of its lines, with some room below and above. The name of a line should say that it belongs there.",
        ),
        example("Bars", draw("bar", _YEARS, [dividends, interest], title="Income per year", **by_year)),
        example(
            "Stacked bars",
            draw("bar", _YEARS, [dividends, interest, fees], title="Per year, added up", stacked=True, **by_year),
            "For parts that add up to a total.",
        ),
        example("Doughnut", draw("doughnut", kinds, [allocation], title="Assets by kind", decimals=0)),
        example(
            "Pie",
            draw("pie", kinds[:3], [ChartSeries("Value", allocation.values[:3])], title="Three kinds", decimals=0),
            "For a few parts of one whole. With more slices than colors, those at the end "
            "of the list are added up as \u201cOther\u201d.",
        ),
    )
