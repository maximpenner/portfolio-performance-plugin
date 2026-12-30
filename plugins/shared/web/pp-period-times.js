/*
 * What is typed into the fields of <pp-period>, as points in time. Nothing
 * here knows the page.
 *
 * A point in time is a text that ends with the minute, "2024-02-01T09:30": the
 * order of such texts is the order of time. Both ends belong to the period, and
 * a minute is all of its seconds.
 */
window.ppPeriodTimes = (function () {
    'use strict';

    const FIRST_MINUTE = '00:00';
    const LAST_MINUTE = '23:59';

    /** The time that was typed: "9:30", "09.30" and "930" are "09:30". Empty if it is none. */
    function timeOf(text) {
        const parts = text.trim().match(/^(\d{1,2})[:.]?(\d{2})$/);
        if (!parts || Number(parts[1]) > 23 || Number(parts[2]) > 59) {
            return '';
        }
        return parts[1].padStart(2, '0') + ':' + parts[2];
    }

    /**
     * The two ends of a period, from what was entered.
     *
     * @param {string} day - "2024-02-01", or empty: then there is no limit
     * @param {string} [time] - from timeOf(); empty: all of the day is included
     */
    function startOf(day, time) {
        return day ? day + 'T' + (time || FIRST_MINUTE) : '';
    }

    function endOf(day, time) {
        return day ? day + 'T' + (time || LAST_MINUTE) : '';
    }

    /** Whether the period ends before it begins. */
    function isBackwards(from, to) {
        return Boolean(from && to) && from > to;
    }

    return {
        FIRST_MINUTE: FIRST_MINUTE,
        LAST_MINUTE: LAST_MINUTE,
        timeOf: timeOf,
        startOf: startOf,
        endOf: endOf,
        isBackwards: isBackwards,
    };
})();
