/*
 * What the shares of a tranche carry: the Vorabpauschale of each year that
 * counts for them, what was paid of the tax on it and what is still open, and
 * what they are worth now. All of it depends on what is entered in the page, so
 * it is calculated there. Which shares there are and in which years they were
 * held says lots.py.
 *
 * Only figures in, figures out: nothing here knows the page. Nothing is
 * rounded either; that is done where a figure is written.
 */
window.ppTaxTranches = (function () {
    'use strict';

    const MONTHS = 12;
    // less than this is shown as nothing
    const NOTHING = window.ppTaxCents.NOTHING;

    /** The sum of a figure; null if one of the results does not have it, or if there is none. */
    function sumOf(results, figure) {
        const isComplete = results.length > 0 && results.every((result) => result[figure] !== null);
        return isComplete ? results.reduce((sum, result) => sum + result[figure], 0) : null;
    }

    /**
     * The sum of what is known of it; null if nothing is. Also if something is not known and the rest adds up to
     * nothing: that is no 0.
     */
    function sumOfKnown(results, figure) {
        const known = results.filter((result) => result[figure] !== null);
        const sum = sumOf(known, figure);

        return known.length < results.length && sum !== null && sum < NOTHING ? null : sum;
    }

    /**
     * The part a lot has in a row. A row belongs to all shares that were held at the end of its year; each share has
     * a part of it by the months it counts for.
     *
     * @param {Array<number>} year - of the lot: the place of the row, and the months
     */
    function partOfRow(lot, year, rows) {
        return lot.shares * year[1] / MONTHS / rows[year[0]].countedShares;
    }

    /**
     * What a sale deducts for one share of a lot: the Vorabpauschale of all its years.
     *
     * @param {{shares: number, earlier: number, years: Array<Array<number>>}} lot - "earlier": of one share, from
     *        before the file; "years": the place of the row and the months, for each year
     * @param {Array<{counted: number, countedShares: number}>} rows - what counts of each row for all its shares,
     *        see lump_sum.js
     */
    function deductedOf(lot, rows) {
        const carried = lot.years.reduce(
            (sum, year) => sum + rows[year[0]].counted * partOfRow(lot, year, rows), 0
        );
        return lot.earlier + carried / lot.shares;
    }

    /**
     * What a lot has of the Vorabpauschale of a year and of the tax on it: its part of each figure of the row. null: it
     * cannot be calculated. What is no fund has neither.
     */
    function yearOf(lot, year, rows) {
        const row = rows[year[0]];
        const part = partOfRow(lot, year, rows);
        const ofFund = (figure) => (!row.isFund ? 0 : row.tax === null ? null : figure * part);

        return {
            row: year[0],
            months: year[1],
            lumpSum: ofFund(row.counted),
            tax: ofFund(row.tax),
            paid: row.paid * part,
            open: ofFund(row.open),
        };
    }

    /**
     * The Vorabpauschale of each year of a lot, and the tax on it.
     *
     * @param {object} lot - as for deductedOf(). Shares that are still held have the "running" year besides, in the
     *        same form as the others
     * @param {Array<{counted: number, countedShares: number, isFund: boolean, tax: (number|null), paid: number,
     *        open: (number|null)}>} rows - the same, with the tax on each row, and what is paid and still open of it
     * @returns {{perShare: number, isComplete: boolean, paid: number, open: (number|null),
     *        expected: (number|null), years: Array<object>, running: (object|null)}} perShare: what a sale deducts
     *        for one share; isComplete: that is the Vorabpauschale of all its years, none of them cannot be
     *        calculated. The rest is for all shares: paid and open of the tax on all years, and what is expected for
     *        the running one, which is in neither of the two. The years are those of yearOf(). One whose tax is not
     *        known is left out of the sum, see sumOfKnown()
     */
    function carriedBy(lot, rows) {
        const years = lot.years.map((year) => yearOf(lot, year, rows));
        const running = lot.running ? yearOf(lot, lot.running, rows) : null;

        return {
            perShare: deductedOf(lot, rows),
            isComplete: years.every((year) => year.lumpSum !== null),
            paid: years.reduce((sum, year) => sum + year.paid, 0),
            open: years.length === 0 ? 0 : sumOfKnown(years, 'open'),
            expected: running === null ? 0 : running.tax,
            years: years,
            running: running,
        };
    }

    /** A change as a part of the cost; null without a change, or if nothing was paid. */
    function partOf(cost, change) {
        return change === null || cost <= 0 ? null : change / cost;
    }

    /**
     * The tax on a gain. A loss has none: it can lower the tax on other gains, but not below nothing.
     *
     * @param {number|null} gain - null if unknown
     * @param {number} taxedPart - of a gain: 0.7 for an equity fund
     * @param {number} taxRate - 0.26375 for 26.375 %
     */
    function taxOf(gain, taxedPart, taxRate) {
        return gain === null ? null : Math.max(0, gain) * taxedPart * taxRate;
    }

    /**
     * What a lot is worth at a price, against what it cost and what was taxed before.
     *
     * @param {{shares: number, cost: (number|null)}} lot - cost: of one share with its fees; null if unknown
     * @param {number|null} deducted - the Vorabpauschale of one share, of all years; null if that of a year is not
     *        known
     * @param {number|null} price - of one share now; null if unknown
     * @returns {{cost: (number|null), value: (number|null), change: (number|null), changePercent: (number|null),
     *        deducted: (number|null), gain: (number|null)}} change: against the cost, before the Vorabpauschale is
     *        deducted; gain: after it. null: a figure is missing
     */
    function valueOf(lot, deducted, price) {
        const cost = lot.cost === null ? null : lot.cost * lot.shares;
        const value = price === null ? null : price * lot.shares;
        const change = cost === null || value === null ? null : value - cost;
        const ofAll = deducted === null ? null : deducted * lot.shares;

        return {
            cost: cost,
            value: value,
            change: change,
            changePercent: partOf(cost, change),
            deducted: ofAll,
            gain: change === null || ofAll === null ? null : change - ofAll,
        };
    }

    /** Adds up the results of valueOf(), each with what is "paid", "open" and "expected" of carriedBy(). */
    function totalOf(results) {
        const total = {};
        ['cost', 'value', 'change', 'deducted', 'gain', 'paid'].forEach(function (figure) {
            total[figure] = sumOf(results, figure);
        });
        // a security without a price at the start of a year does not hide the tax on all others, see sumOfKnown()
        ['open', 'expected'].forEach((figure) => { total[figure] = sumOfKnown(results, figure); });
        total.changePercent = partOf(total.cost, total.change);
        return total;
    }

    return { deductedOf: deductedOf, carriedBy: carriedBy, taxOf: taxOf, valueOf: valueOf, totalOf: totalOf };
})();
