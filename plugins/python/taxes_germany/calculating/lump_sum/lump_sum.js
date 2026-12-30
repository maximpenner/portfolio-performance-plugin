/*
 * The steps of the calculation of a Vorabpauschale that depend on what is
 * entered in the page: what counts of it, and the tax on that. They
 * therefore run in the page. Everything before them is calculated in Python,
 * see lump_sum.py.
 *
 * Only figures in, figures out: nothing here knows the page. The rates of the
 * law are not in this file either; they arrive from rules.py.
 */
window.ppTaxLumpSum = (function () {
    'use strict';

    const FIGURES = ['lumpSum', 'taxable', 'losses', 'exempted', 'tax', 'paid', 'open'];

    function roundToCents(value) {
        return Math.round((value + Number.EPSILON) * 100) / 100;
    }

    /**
     * What counts of one Vorabpauschale.
     *
     * @param {number|null} calculated - for all shares; null if it could not be calculated
     * @param {number|undefined} entered - what counts in its place: 0 for none
     * @param {number|null} taxFree - the tax-free part for the type of the security, 0.3 for 30 %; null if the
     *        security is no fund: it has no Vorabpauschale
     * @returns {{counted: number, lumpSum: (number|null), taxable: (number|null)}} counted is not rounded: it is what
     *        a sale deducts later, 0 if there is nothing or if it is not known. The others are null then
     */
    function countOf(calculated, entered, taxFree) {
        const counted = typeof entered === 'number' ? entered : calculated;

        if (counted === null || taxFree === null) {
            return { counted: 0, lumpSum: null, taxable: null };
        }
        return { counted: counted, lumpSum: roundToCents(counted), taxable: roundToCents(counted * (1 - taxFree)) };
    }

    /**
     * The tax on it.
     *
     * @param {{change: number, taxed: number}|undefined} step - of yearOf() in loss_pots.js: what the losses leave of
     *        it; undefined if it is not known what is taxable
     * @param {number} order - how much of an exemption order is used for it, at most what the losses leave
     * @param {number} taxRate - 0.26375 for 26.375 %
     * @returns {{losses: (number|null), exempted: (number|null), tax: (number|null)}} what the losses and the exemption
     *        order cover, so that no tax is due on it, and the tax on the rest. null: not known
     */
    function taxOf(step, order, taxRate) {
        if (step === undefined) {
            return { losses: null, exempted: null, tax: null };
        }
        const exempted = Math.min(order, step.taxed);

        return {
            losses: roundToCents(-step.change),
            exempted: roundToCents(exempted),
            tax: roundToCents((step.taxed - exempted) * taxRate),
        };
    }

    /** What is not paid yet of a tax; null if it is not known. */
    function openOf(tax, paid) {
        return tax === null ? null : Math.max(0, roundToCents(tax - paid));
    }

    /**
     * Adds up rows: those of a year, or of a securities account in a year. What is not known of a row is left out.
     *
     * @param {Array<object>} rows - results of countOf() and taxOf(), each with what is "paid" of the tax and what is
     *        "open"
     * @returns {{lumpSum: (number|null), taxable: (number|null), losses: (number|null), exempted: (number|null),
     *        tax: (number|null), paid: number, open: (number|null)}} null: not known of any row
     */
    function totalOf(rows) {
        const total = {};

        FIGURES.forEach(function (figure) {
            const known = rows.map((row) => row[figure]).filter((amount) => amount !== null);
            total[figure] = known.length === 0 ? null : known.reduce((sum, amount) => roundToCents(sum + amount), 0);
        });
        return total;
    }

    return { countOf: countOf, taxOf: taxOf, openOf: openOf, totalOf: totalOf };
})();
