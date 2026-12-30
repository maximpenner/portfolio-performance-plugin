/*
 * Shows the net worth of the period that is entered in the time filter, marks
 * what stands out in it, draws the exponential curve that comes closest to it,
 * and writes both below the chart. What stands out is found by extremes.js, the
 * curve by exponential.js.
 *
 * The chart has all days and shows those of the period: zooming in to it and
 * moving it enter another period.
 */
(function () {
    'use strict';

    const data = JSON.parse(document.getElementById('progression-data').textContent);
    const texts = data.texts;
    const filter = document.querySelector('pp-period');
    const chart = document.querySelector('pp-chart');

    // read once: the chart replaces it with what it is handed
    const made = JSON.parse(chart.querySelector('[type="application/json"]').textContent);
    const values = made.series[0].values;

    const SHARE_DECIMALS = 2;

    // only to write figures: nothing that is entered here is kept
    const fields = window.ppFields({ format: data.format, key: 'progression' });

    /** The element with this name in "data-progression". */
    function part(name) {
        return document.querySelector('[data-progression="' + name + '"]');
    }

    /** "{amount} on {day}" with what is handed over */
    function filled(text, contents) {
        return text.replace(/\{(\w+)\}/g, function (_, name) {
            return contents[name];
        });
    }

    function amount(value) {
        return fields.amount(value, data.currency);
    }

    /** 0.08 as "+8.00 %" */
    function gain(rate) {
        const text = fields.percent(rate, SHARE_DECIMALS);
        return rate > 0 && text !== fields.percent(0, SHARE_DECIMALS) ? '+' + text : text;
    }

    function daysAs(count) {
        return count === 1 ? texts.oneDay : filled(texts.days, { count: fields.format(count, 0) });
    }

    // --------------------------------------------------------------- chart

    // the days of the period are counted from its first one, those of the chart from the first of all

    function seriesFor(curve, range) {
        const series = [made.series[0]];
        if (curve) {
            series.push({
                // among the marks a text for it would have no place of its own
                label: filled(texts.inChart.curve, { gain: gain(curve.perYear) }),
                // there is no curve outside of the period
                values: Array(range.start).fill(null).concat(curve.values),
            });
        }
        return series;
    }

    function marksFor(found, shown, range) {
        return ['highest', 'lowest'].map(function (name) {
            const day = found[name];
            const text = filled(texts.inChart[name], { amount: amount(shown[day]) });
            return { series: 0, at: range.start + day, text: text };
        });
    }

    function linesFor(found, shown, range) {
        const lines = [];

        /** Level with a top, from its day to another one. */
        function level(top, day, looks) {
            lines.push(Object.assign({
                from: { at: range.start + top, value: shown[top] },
                to: { at: range.start + day, value: shown[top] },
            }, looks));
        }

        if (found.drawdown) {
            const top = found.drawdown.top;
            const bottom = found.drawdown.bottom;

            // from the top over to the day of the lowest value, and there down to it
            level(top, bottom, { dashed: true });
            lines.push({
                from: { at: range.start + bottom, value: shown[top] },
                to: { at: range.start + bottom, value: shown[bottom] },
                arrow: 'end',
                text: filled(texts.inChart.drawdown, { share: fields.percent(-found.drawdown.share, SHARE_DECIMALS) }),
            });
        }
        if (found.recovery) {
            level(found.recovery.top, found.recovery.again, {
                arrow: 'both',
                text: filled(texts.inChart.recovery, { days: daysAs(found.recovery.days) }),
            });
        }
        if (found.open) {
            level(found.open.top, shown.length - 1, {
                arrow: 'end',
                text: filled(texts.inChart.open, { days: daysAs(found.open.days) }),
            });
        }
        return lines;
    }

    // ------------------------------------------------------------ below it

    function describe(found, shown, curve, start, days) {
        function point(day) {
            return filled(texts.below.point, { amount: amount(shown[day]), day: days[day] });
        }

        function drawdown(fall) {
            return filled(texts.below.drawdown, {
                share: fields.percent(-fall.share, SHARE_DECIMALS),
                change: amount(-fall.amount),
                before: amount(shown[fall.top]),
                from: days[fall.top],
                after: amount(shown[fall.bottom]),
                to: days[fall.bottom],
            });
        }

        function recovery(time) {
            return filled(texts.below.recovery, {
                days: daysAs(time.days),
                amount: amount(shown[time.top]),
                from: days[time.top],
                to: days[time.again],
            });
        }

        function open(time) {
            return filled(texts.below.open, {
                days: daysAs(time.days),
                amount: amount(shown[time.top]),
                from: days[time.top],
            });
        }

        function growth() {
            const end = days.length - 1;
            return filled(texts.below.curve, {
                gain: gain(curve.perYear),
                before: amount(curve.values[start]),
                from: days[start],
                after: amount(curve.values[end]),
                to: days[end],
            });
        }

        part('highest').textContent = point(found.highest);
        part('lowest').textContent = point(found.lowest);
        part('drawdown').textContent = found.drawdown ? drawdown(found.drawdown) : texts.below.none;
        part('recovery').textContent = (found.recovery ? recovery(found.recovery) : texts.below.none)
            + (found.open ? '. ' + open(found.open) : '');
        part('curve').textContent = curve ? growth() : texts.below.noCurve;
    }

    // ---------------------------------------------------------------- page

    let drawn = null;

    function show() {
        const period = filter.period;
        const range = window.progressionExtremes.daysIn(data.firstDay, values.length, period);
        const isEmpty = range.start === range.end;

        part('nothing').textContent = period.isBackwards ? texts.backwards : texts.noDay;
        part('nothing').hidden = !isEmpty;
        part('figures').hidden = isEmpty;

        // another time of day, for example, leaves the same days
        const key = range.start + '-' + range.end;
        if (isEmpty || key === drawn) {
            return;
        }
        drawn = key;

        const days = made.categories.slice(range.start, range.end);
        const shown = values.slice(range.start, range.end);
        const found = window.progressionExtremes.of(shown);
        const start = window.progressionExponential.startIn(data.booked, range);
        const curve = start === null ? null : window.progressionExponential.of(shown, start);

        chart.update(Object.assign({}, made, {
            title: filled(texts.title, { from: days[0], to: days[days.length - 1] }),
            series: seriesFor(curve, range),
            marks: marksFor(found, shown, range),
            lines: linesFor(found, shown, range),
            range: { from: range.start, to: range.end - 1 },
        }));
        describe(found, shown, curve, start, days);
    }

    filter.addEventListener('input', show);
    chart.addEventListener('pp-range-shown', function (event) {
        const range = event.detail.range || { from: 0, to: values.length - 1 };

        filter.show(
            window.progressionExtremes.dayAt(data.firstDay, range.from),
            window.progressionExtremes.dayAt(data.firstDay, range.to)
        );
        if (!event.detail.isMoving) {
            show();
        }
    });
    show();
})();
