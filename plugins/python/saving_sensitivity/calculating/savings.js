/*
 * What an initial sum and regular savings grow to with compound interest, and
 * what the final sum would be if one of the entries were another one. Every
 * figure depends on what is entered in the page, so all of the calculation
 * runs in the page.
 *
 * Only figures in, figures out: nothing here knows the page. Nothing is
 * rounded either; that is done where a figure is written.
 *
 * What is entered arrives as it stands in the fields, a rate in percent. A
 * rate that is handed back is a fraction: 0.03 for 3 %.
 */
window.ppSavingSensitivity = (function () {
    'use strict';

    const PERCENT = 100;
    const MONTHS_PER_YEAR = 12;
    // how many months lie between two payments, or between two days on which interest is credited
    const MONTHS = { monthly: 1, quarterly: 3, yearly: 12 };
    const INTERVALS = Object.keys(MONTHS);
    const IN_ADVANCE = 'advance';
    const IN_ARREARS = 'arrears';

    // ------------------------------------------ how far each entry is varied

    // an amount: from nothing to twice the entry, in steps of a tenth of it
    const AMOUNT_STEPS = 20;
    // up to where it is varied if nothing is entered
    const INITIAL_WITHOUT_ENTRY = 20000;
    const SAVING_WITHOUT_ENTRY = 1000;
    // a rate: five percentage points to each side, in steps of a half
    const RATE_REACH = 5;
    const RATE_STEP = 0.5;
    // the duration: ten years to each side
    const YEARS_REACH = 10;

    function sumOf(rows, name) {
        return rows.reduce((sum, row) => sum + row[name], 0);
    }

    function column(rows, name) {
        return rows.map((row) => row[name]);
    }

    /** The entries with one or several of them replaced. */
    function changed(entries, changes) {
        return Object.assign({}, entries, changes);
    }

    /**
     * The savings followed month by month.
     *
     * Every month earns a twelfth of the yearly rate on all that was paid in and credited before. What is earned is
     * credited at the end of each month, quarter or year, and earns interest itself from then on.
     *
     * @param {object} entries - as planOf() takes them
     * @returns {Array<{year: number, saving: number, savings: number, interest: number, sum: number}>} for each year
     *        its number, the saving rate, what was saved and credited in it, and the sum at its end
     */
    function yearsOf(entries) {
        const monthly = entries.interest / PERCENT / MONTHS_PER_YEAR;
        const savingMonths = MONTHS[entries.savingInterval];
        const interestMonths = MONTHS[entries.interestInterval];
        const plan = [];
        let sum = entries.initial;

        for (let year = 1; year <= entries.years; year++) {
            const saving = entries.saving * Math.pow(1 + entries.increase / PERCENT, year - 1);
            let savings = 0;
            let interest = 0;
            // earned, but not credited yet
            let earned = 0;

            for (let month = 1; month <= MONTHS_PER_YEAR; month++) {
                if (entries.timing === IN_ADVANCE && (month - 1) % savingMonths === 0) {
                    sum += saving;
                    savings += saving;
                }
                earned += sum * monthly;
                if (entries.timing === IN_ARREARS && month % savingMonths === 0) {
                    sum += saving;
                    savings += saving;
                }
                if (month % interestMonths === 0) {
                    sum += earned;
                    interest += earned;
                    earned = 0;
                }
            }
            plan.push({ year: year, saving: saving, savings: savings, interest: interest, sum: sum });
        }
        return plan;
    }

    /**
     * What was paid in and what it has grown to.
     *
     * @param {object} entries - as planOf() takes them
     * @returns {{paidIn: number, sum: number}}
     */
    function resultOf(entries) {
        const years = yearsOf(entries);
        return { paidIn: entries.initial + sumOf(years, 'savings'), sum: years[years.length - 1].sum };
    }

    // ------------------------------------------------- one entry is varied

    /** From nothing to twice the amount, or to "without" if the amount is nothing. */
    function amountsAround(amount, without) {
        const values = [];
        const most = amount > 0 ? 2 * amount : without;
        for (let step = 0; step <= AMOUNT_STEPS; step++) {
            values.push(most * step / AMOUNT_STEPS);
        }
        return { values: values, at: amount > 0 ? AMOUNT_STEPS / 2 : 0 };
    }

    /**
     * To both sides of a figure, in equal steps. What would be below the lowest or above the highest is left out.
     *
     * @returns {{values: Array<number>, at: number}} the figures, and the place of the one in the middle
     */
    function stepsAround(value, reach, step, lowest, highest) {
        const count = Math.round(reach / step);
        const values = [];
        let at = 0;
        for (let index = -count; index <= count; index++) {
            const varied = value + index * step;
            if (index === 0) {
                at = values.length;
            }
            if (index === 0 || (varied >= lowest && varied <= highest)) {
                values.push(varied);
            }
        }
        return { values: values, at: at };
    }

    /** A chart of the final sum and of what was paid in, over the figures of one entry. */
    function variation(entries, name, range) {
        const results = range.values.map((value) => resultOf(changed(entries, { [name]: value })));
        return {
            categories: range.values,
            series: [column(results, 'sum'), column(results, 'paidIn')],
            mark: range.at,
        };
    }

    // ------------------------------------------- other times are compared

    /** The same amount per year, paid in other intervals or at another time. */
    function paidLike(entries, interval, timing) {
        return changed(entries, {
            saving: entries.saving * MONTHS[interval] / MONTHS[entries.savingInterval],
            savingInterval: interval,
            timing: timing,
        });
    }

    function chartsOf(entries, years) {
        const sum = resultOf(entries).sum;

        // what was saved and credited up to the end of each year, from the first day on
        function until(name) {
            let soFar = 0;
            return [0].concat(years.map((row) => (soFar += row[name])));
        }

        // each with what stands along its axis, or null for what the page says there, the figures of its series in
        // the order of the page, and the place of what is entered
        return {
            growth: {
                categories: [0].concat(column(years, 'year')),
                series: [[0].concat(column(years, 'year')).map(() => entries.initial), until('savings'),
                    until('interest')],
            },
            saving: variation(entries, 'saving', amountsAround(entries.saving, SAVING_WITHOUT_ENTRY)),
            interest: variation(entries, 'interest', stepsAround(entries.interest, RATE_REACH, RATE_STEP, 0, PERCENT)),
            initial: variation(entries, 'initial', amountsAround(entries.initial, INITIAL_WITHOUT_ENTRY)),
            years: variation(entries, 'years', stepsAround(entries.years, YEARS_REACH, 1, 1, Infinity)),
            increase: variation(entries, 'increase', stepsAround(entries.increase, RATE_REACH, RATE_STEP, 0, PERCENT)),
            timing: {
                categories: null,
                series: [IN_ADVANCE, IN_ARREARS].map((timing) =>
                    INTERVALS.map((interval) => resultOf(paidLike(entries, interval, timing)).sum - sum)),
            },
            crediting: {
                categories: null,
                series: [INTERVALS.map((interval) =>
                    resultOf(changed(entries, { interestInterval: interval })).sum - sum)],
            },
        };
    }

    /**
     * @param {{initial: number, saving: number, savingInterval: string, timing: string, increase: number,
     *        interest: number, interestInterval: string, years: number}} entries - as the fields of the page name them
     * @returns {{figures: object, sums: object, tables: {years: Array<object>}, charts: object}} the key figures,
     *        the sums of all years, each of these years and the figures of each chart
     */
    function planOf(entries) {
        const years = yearsOf(entries);
        const savings = sumOf(years, 'savings');
        const interest = sumOf(years, 'interest');
        const paidIn = entries.initial + savings;
        const finalSum = years[years.length - 1].sum;

        const perYear = MONTHS_PER_YEAR / MONTHS[entries.interestInterval];
        const perPeriod = entries.interest / PERCENT / perYear;

        return {
            figures: {
                initial: entries.initial,
                payments: entries.years * MONTHS_PER_YEAR / MONTHS[entries.savingInterval],
                lastSaving: years[years.length - 1].saving,
                savings: savings,
                paidIn: paidIn,
                interest: interest,
                finalSum: finalSum,
                interestShare: finalSum > 0 ? interest / finalSum : null,
                interestPerPeriod: perPeriod,
                effectiveRate: Math.pow(1 + perPeriod, perYear) - 1,
            },
            sums: { savings: savings, interest: interest },
            tables: { years: years },
            charts: chartsOf(entries, years),
        };
    }

    return {
        yearsOf: yearsOf,
        planOf: planOf,
    };
})();
