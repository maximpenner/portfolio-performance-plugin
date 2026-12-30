/*
 * The loan taken by selling a box spread. Every figure depends on what is
 * entered in the page, so all of the calculation runs in the page.
 *
 * Only figures in, figures out: nothing here knows the page. Nothing is
 * rounded either; that is done where a figure is written.
 *
 * A rate is a fraction per year: 0.03 for 3 %.
 */
window.ppBoxSpreadLoan = (function () {
    'use strict';

    const DAYS_PER_YEAR = 365;
    const MS_PER_DAY = 86400000;

    // of the curve: one point every 0.02 %, counted in hundredths of a percent to stay exact
    const UNITS_PER_ONE = 10000;
    const UNITS_PER_PERCENT = 100;
    const CURVE_STEP_UNITS = 2;
    const CURVE_END_UNITS = 300;
    // a rate of -100 % and below has no price
    const CURVE_LOWEST_UNITS = -9900;
    // more steps than this make a drawing slower, not better
    const MOST_STEPS = 500;

    /**
     * @param {string} day - "2027-01-15"
     * @returns {number|null} the day as a count of days; null if the text is no day
     */
    function dayNumber(day) {
        const parts = /^(\d{4})-(\d{2})-(\d{2})$/.exec(day || '');
        if (!parts) {
            return null;
        }

        const time = Date.UTC(Number(parts[1]), Number(parts[2]) - 1, Number(parts[3]));
        // the 30th of February is no day, although it can be counted
        const isReal = new Date(time).toISOString().slice(0, 10) === day;

        return isReal ? Math.round(time / MS_PER_DAY) : null;
    }

    /**
     * The days from one day to another, as the calendar counts them.
     *
     * @param {string} start - "2027-01-15"
     * @param {string} end - "2027-06-18"
     * @returns {number|null} negative if the end is before the start; null if one text is no day
     */
    function daysBetween(start, end) {
        const first = dayNumber(start);
        const last = dayNumber(end);

        return first === null || last === null ? null : last - first;
    }

    /** What is paid back at expiry: the difference of the strikes, in money. */
    function faceValueOf(conditions) {
        return (conditions.upperStrike - conditions.lowerStrike) * conditions.multiplier;
    }

    /**
     * The loan that selling the box at a price is.
     *
     * @param {{upperStrike: number, lowerStrike: number, multiplier: number, fees: number, days: number}} conditions
     *        days from the day the amount is received to the expiry
     * @param {number} fillPrice - the price the box is sold for
     * @returns {{fillPrice: number, days: number, faceValue: number, proceeds: number, interest: number,
     *        rate: number}|null} proceeds is what is received after fees, faceValue what is
     *        paid back, rate the interest per year with interest on interest. null
     *        if that is no loan: nothing is paid back, nothing is received, or no
     *        day lies between
     */
    function loanOf(conditions, fillPrice) {
        const faceValue = faceValueOf(conditions);
        const proceeds = fillPrice * conditions.multiplier - conditions.fees;

        if (!(faceValue > 0) || !(proceeds > 0) || !(conditions.days > 0)) {
            return null;
        }

        return {
            fillPrice: fillPrice,
            days: conditions.days,
            faceValue: faceValue,
            proceeds: proceeds,
            interest: faceValue - proceeds,
            rate: Math.pow(faceValue / proceeds, DAYS_PER_YEAR / conditions.days) - 1,
        };
    }

    /** The price the box must be sold for to pay this rate: loanOf() the other way round. */
    function fillPriceFor(conditions, rate) {
        const proceeds = faceValueOf(conditions) / Math.pow(1 + rate, conditions.days / DAYS_PER_YEAR);

        return (proceeds + conditions.fees) / conditions.multiplier;
    }

    /**
     * The fill price for a row of rates: from 0 % to 3 %, and further in
     * whole percent as far as needed to contain the rate of the loan.
     *
     * @param {object} conditions - as for loanOf()
     * @param {number} rate - of the loan
     * @returns {Array<{rate: number, fillPrice: number}>}
     */
    function curveOf(conditions, rate) {
        const units = rate * UNITS_PER_ONE;
        const first = Math.max(
            CURVE_LOWEST_UNITS,
            Math.min(0, Math.floor(units / UNITS_PER_PERCENT) * UNITS_PER_PERCENT)
        );
        const last = Math.max(CURVE_END_UNITS, Math.ceil(units / UNITS_PER_PERCENT) * UNITS_PER_PERCENT);

        // a wide range is drawn with wider steps
        const step = CURVE_STEP_UNITS * Math.ceil((last - first) / CURVE_STEP_UNITS / MOST_STEPS);

        const points = [];
        for (let at = first; at <= last; at += step) {
            points.push({ rate: at / UNITS_PER_ONE, fillPrice: fillPriceFor(conditions, at / UNITS_PER_ONE) });
        }
        return points;
    }

    return {
        daysBetween: daysBetween,
        loanOf: loanOf,
        fillPriceFor: fillPriceFor,
        curveOf: curveOf,
    };
})();
