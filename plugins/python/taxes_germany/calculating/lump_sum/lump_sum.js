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

    const cents = window.ppTaxCents;

    const FIGURES = ['estimated', 'estimatedTaxable', 'estimatedTax', 'lumpSum', 'taxable', 'plainTax'];

    /**
     * What counts of one Vorabpauschale.
     *
     * @param {number|null} calculated - for all shares; null if it could not be calculated
     * @param {number|undefined} entered - what counts in its place: 0 for none
     * @param {number|null} taxFree - the tax-free part for the type of the security, 0.3 for 30 %; null if the
     *        security is no fund: it has no Vorabpauschale
     * @param {{flat: number, surcharge: number}} rates - of the tax, see taxOn() in cents.js
     * @returns {{counted: number, estimated: (number|null), estimatedTaxable: (number|null),
     *        estimatedTax: (number|null), lumpSum: (number|null), taxable: (number|null),
     *        plainTax: (number|null)}} counted is not rounded: it is what a sale deducts later, 0 if there is
     *        nothing or if it is not known; lumpSum, taxable and plainTax are null then. plainTax is the tax on
     *        all that is taxable, before losses and an exemption order cover a part of it. estimated is the
     *        calculated amount, whatever is entered, estimatedTaxable what is taxable of that one and
     *        estimatedTax the tax on it: null if there is none
     */
    function countOf(calculated, entered, taxFree, rates) {
        const counted = typeof entered === 'number' ? entered : calculated;
        const isEstimated = calculated !== null && taxFree !== null;
        const estimates = {
            estimated: isEstimated ? cents.round(calculated) : null,
            estimatedTaxable: isEstimated ? cents.round(calculated * (1 - taxFree)) : null,
            estimatedTax: isEstimated ? cents.taxOn(calculated * (1 - taxFree), rates) : null,
        };

        if (counted === null || taxFree === null) {
            return Object.assign({ counted: 0, lumpSum: null, taxable: null, plainTax: null }, estimates);
        }
        return {
            counted: counted,
            estimated: estimates.estimated,
            estimatedTaxable: estimates.estimatedTaxable,
            estimatedTax: estimates.estimatedTax,
            lumpSum: cents.round(counted),
            taxable: cents.round(counted * (1 - taxFree)),
            plainTax: cents.taxOn(counted * (1 - taxFree), rates),
        };
    }

    /**
     * The tax on it.
     *
     * @param {{change: number, exempted: number, owed: number}|undefined} step - of banksOf() in banks.js: what the
     *        losses and the exemption order leave of it; undefined if it is not known what is taxable
     * @returns {{losses: (number|null), exempted: (number|null), tax: (number|null)}} what the losses and the exemption
     *        order cover, so that no tax is due on it, and the tax on the rest. null: not known
     */
    function taxOf(step) {
        if (step === undefined) {
            return { losses: null, exempted: null, tax: null };
        }
        return { losses: cents.round(-step.change), exempted: cents.round(step.exempted), tax: cents.round(step.owed) };
    }

    /** What is not paid yet of a tax; null if it is not known. */
    function openOf(tax, paid) {
        return tax === null ? null : Math.max(0, cents.round(tax - paid));
    }

    /**
     * Adds up rows: those of a year, or of a securities account in a year. What is not known of a row is left out.
     *
     * @param {Array<object>} rows - results of countOf()
     * @returns {{estimated: (number|null), estimatedTaxable: (number|null), estimatedTax: (number|null),
     *        lumpSum: (number|null), taxable: (number|null), plainTax: (number|null)}} null: not known of any
     *        row
     */
    function totalOf(rows) {
        const total = {};

        FIGURES.forEach(function (figure) {
            total[figure] = cents.sumOf(rows.map((row) => row[figure]));
        });
        return total;
    }

    return { countOf: countOf, taxOf: taxOf, openOf: openOf, totalOf: totalOf };
})();
