/*
 * What stands out in the net worth of a period. The period is entered in the
 * page, so this runs there. Nothing here knows the page.
 *
 * Days are counted from 0, from the first one of the figures handed over.
 */
window.progressionExtremes = (function () {
    'use strict';

    const MILLIS_PER_DAY = 24 * 60 * 60 * 1000;
    const END_OF_DAY = 'T23:59';

    /** "2024-02-01" as a number that goes up by one from day to day */
    function numberOf(day) {
        return Math.round(Date.parse(day + 'T00:00:00Z') / MILLIS_PER_DAY);
    }

    /** The day with a number of days after another one: "2018-01-02" and 30 are "2018-02-01". */
    function dayAt(firstDay, days) {
        return new Date((numberOf(firstDay) + days) * MILLIS_PER_DAY).toISOString().slice(0, 10);
    }

    /**
     * The days whose end is in a period: a figure is the net worth at the end of its day.
     *
     * @param {string} firstDay - "2018-01-02", the day of the first figure
     * @param {number} count - how many days have a figure
     * @param {{from: string, to: string}} period - "2018-01-02T00:00", as <pp-period> hands it over;
     *        an empty end is no limit
     * @returns {{start: number, end: number}} from "start" on, and before "end"; alike if there are none
     */
    function daysIn(firstDay, count, period) {
        const first = numberOf(firstDay);
        const start = period.from ? numberOf(period.from.slice(0, 10)) - first : 0;

        const last = period.to.slice(0, 10);
        const end = period.to ? numberOf(last) - first + (period.to >= last + END_OF_DAY ? 1 : 0) : count;

        const within = Math.min(count, Math.max(0, start));
        return { start: within, end: Math.max(within, Math.min(count, end)) };
    }

    /**
     * @param {Array<number>} values - one per day, at least one
     * @returns {{
     *     highest: number,
     *     lowest: number,
     *     drawdown: ?{top: number, bottom: number, share: number, amount: number},
     *     recovery: ?{top: number, again: number, days: number},
     *     open: ?{top: number, days: number}
     * }}
     * - highest, lowest: the day; of several the first one
     * - drawdown: the largest fall from a top, as a share of that top, both without a sign; null if
     *   there is none, or only from a top that is not above zero
     * - recovery: the longest time from a top until it was reached again; null if none was
     * - open: the time since a top that was not reached again, if it is longer than that; or null
     */
    function of(values) {
        let highest = 0;
        let lowest = 0;
        let drawdown = null;
        let recovery = null;
        // the last day on which the net worth was as high as never before
        let top = 0;

        values.forEach(function (value, day) {
            if (value > values[highest]) {
                highest = day;
            }
            if (value < values[lowest]) {
                lowest = day;
            }

            if (value >= values[top]) {
                const days = day - top;
                // one day later: it has not been below the top
                if (days > 1 && (recovery === null || days > recovery.days)) {
                    recovery = { top: top, again: day, days: days };
                }
                top = day;
                return;
            }

            const amount = values[top] - value;
            const share = amount / values[top];
            if (values[top] > 0 && (drawdown === null || share > drawdown.share)) {
                drawdown = { top: top, bottom: day, share: share, amount: amount };
            }
        });

        const since = values.length - 1 - top;
        const isLonger = since > (recovery === null ? 0 : recovery.days);

        return {
            highest: highest,
            lowest: lowest,
            drawdown: drawdown,
            recovery: recovery,
            open: isLonger ? { top: top, days: since } : null,
        };
    }

    return { dayAt: dayAt, daysIn: daysIn, of: of };
})();
