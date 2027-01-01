/*
 * The transactions between two points in time. Nothing here knows the page.
 *
 * A point in time is a text that ends with the minute, "2024-02-01T09:30", as
 * <pp-period> hands it over: the order of such texts is the order of time. Both
 * ends belong to the period, and a minute is all of its seconds.
 */
window.transactionPeriod = (function () {
    'use strict';

    /** "2024-02-01T09:30:15" is in the minute "2024-02-01T09:30". */
    const minuteOf = (dateTime) => dateTime.slice(0, 16);

    /** @returns {{from: string, to: string}} the days of the first and of the last row, empty without a row */
    function spanOf(rows) {
        const days = rows.filter((row) => row.dateTime).map((row) => row.dateTime.slice(0, 10)).sort();
        return { from: days[0] || '', to: days[days.length - 1] || '' };
    }

    /**
     * The matches in the period, in the order they have.
     *
     * @param {Array<{row: {dateTime: string}}>} matches a row without a date
     *            is in every period: nobody could find it otherwise
     * @param {{from: string, to: string}} period an empty end is no limit
     */
    function within(matches, period) {
        return matches.filter((match) => {
            const minute = minuteOf(match.row.dateTime);
            return !minute || ((!period.from || period.from <= minute) && (!period.to || minute <= period.to));
        });
    }

    return { spanOf, within };
})();
