/*
 * The exponential curve that comes closest to the net worth of a period: it
 * gains the same percentage every year. The period is entered in the page, so
 * this runs there. Nothing here knows the page.
 *
 * Time 0 of the curve is the first day of the period with a transaction. The
 * net worth is not zero there, as it holds what was booked before, so the
 * curve starts at a height of its own: height * factor ^ days.
 */
window.progressionExponential = (function () {
    'use strict';

    /** as Portfolio Performance counts a year */
    const DAYS_PER_YEAR = 365;
    /** through two days there is always a curve, whatever they are */
    const FEWEST_DAYS = 3;

    /*
     * The growths that are tried: the exponent on the last day, so a curve
     * with 1 has grown to 2.7 times its height. At the ends it is no curve
     * any more, but a jump on the first or on the last day.
     */
    const STEEPEST = 50;
    const STEPS_PER_GROWTH = 4;
    /** how often the space around the best one is narrowed down, each time to 62 % */
    const NARROWED = 50;
    const GOLDEN = (Math.sqrt(5) - 1) / 2;

    /** a gain of 100,000 % per year: only a few days that rise fast have more, and they say nothing about a year */
    const MOST_PER_YEAR = 1000;

    /**
     * The first day of a period with a transaction.
     *
     * @param {Array<number>} booked - the days with a transaction, in their order
     * @param {{start: number, end: number}} days - from "start" on, and before "end"
     * @returns {?number} counted from the first day of the period; null if there is none
     */
    function startIn(booked, days) {
        const first = booked.find((day) => day >= days.start && day < days.end);
        return first === undefined ? null : first - days.start;
    }

    /**
     * Of all curves with this growth the closest one.
     *
     * The squares of the distances to it add up to those of the values less
     * "matched": the curve with the most is the closest of all.
     */
    function curveWith(values, growth) {
        const factor = Math.exp(growth / (values.length - 1));
        let power = 1;
        let products = 0;
        let squares = 0;

        values.forEach(function (value) {
            products += value * power;
            squares += power * power;
            power *= factor;
        });

        // below zero there is no gain in percent
        const height = Math.max(0, products / squares);
        return { growth: growth, height: height, matched: height * height * squares };
    }

    /** The better of two, the first one if they are alike. */
    function closer(first, second) {
        return second.matched > first.matched ? second : first;
    }

    function closestTo(values) {
        let best = curveWith(values, 0);
        for (let step = 1; step <= STEEPEST * STEPS_PER_GROWTH; step++) {
            best = closer(best, curveWith(values, step / STEPS_PER_GROWTH));
            best = closer(best, curveWith(values, -step / STEPS_PER_GROWTH));
        }
        if (Math.abs(best.growth) === STEEPEST) {
            return null;
        }

        // the closest one is between the two neighbors
        let low = best.growth - 1 / STEPS_PER_GROWTH;
        let high = best.growth + 1 / STEPS_PER_GROWTH;
        for (let time = 0; time < NARROWED; time++) {
            const left = curveWith(values, high - (high - low) * GOLDEN);
            const right = curveWith(values, low + (high - low) * GOLDEN);
            if (left.matched >= right.matched) {
                high = right.growth;
            } else {
                low = left.growth;
            }
            best = closer(best, closer(left, right));
        }
        return best;
    }

    /**
     * @param {Array<number>} values - the net worth, one per day
     * @param {number} start - the day that is time 0
     * @returns {?{values: Array<?number>, perYear: number}}
     * - values: the curve on the same days, null before time 0
     * - perYear: its gain in a year, as a fraction
     * null if there are too few days, the net worth is not above zero, or no curve can be told
     */
    function of(values, start) {
        const since = values.slice(start);
        const curve = since.length < FEWEST_DAYS ? null : closestTo(since);
        if (curve === null || curve.height === 0) {
            return null;
        }

        const perDay = curve.growth / (since.length - 1);
        const perYear = Math.exp(perDay * DAYS_PER_YEAR) - 1;
        if (perYear > MOST_PER_YEAR) {
            return null;
        }

        return {
            values: values.map((_, day) => (day < start ? null : curve.height * Math.exp(perDay * (day - start)))),
            perYear: perYear,
        };
    }

    return { startIn: startIn, of: of };
})();
