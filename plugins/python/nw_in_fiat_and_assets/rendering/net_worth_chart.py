"""The chart of the net worth. The line of the asset has no figures yet; ``page.js`` hands them over."""

from parse import Format
from render import ChartAxis, ChartSeries, Formatter, Markup, chart

from calculating import Results

from . import labels

_HEIGHT = 420


def net_worth_chart(results: Results, number_format: Format) -> Markup:
    formatter = Formatter(number_format)
    days = [formatter.date(day) for day in results.days]

    series = [ChartSeries(labels.IN_CURRENCY % results.currency, results.net_worth.values)]
    if results.assets:
        series.append(ChartSeries("", [], on_right=True))

    return chart(
        "line",
        days,
        series,
        title=labels.CHART_TITLE % (days[0], days[-1]),
        x_label=labels.DAY,
        y_label=labels.NET_WORTH,
        unit=results.currency,
        number_format=number_format,
        height=_HEIGHT,
        right_axis=ChartAxis(labels.NET_WORTH_IN_UNITS) if results.assets else None,
    )
