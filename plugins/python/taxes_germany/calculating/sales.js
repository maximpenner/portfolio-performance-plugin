/*
 * What counts of the gain of a past sale for the tax, section 19 (1) of the Investment Tax Act:
 *
 *   gain    = proceeds less the fees of the sale - cost with the fees of the purchase - Vorabpauschale
 *   taxable = gain x (1 - tax-free part of the security type)
 *
 * Which shares it took says sales.py, which Vorabpauschale they carry
 * tranches.js, and which losses lower the tax loss_pots.js.
 *
 * Only figures in, figures out: nothing here knows the page. Nothing is
 * rounded either; that is done where a figure is written.
 */
window.ppTaxSales = (function () {
    'use strict';

    /**
     * @param {{proceeds: (number|null), isCovered: boolean, lots: Array<{shares: number, cost: (number|null)}>}} sale -
     *        proceeds and cost: of one share; isCovered: false if more was sold than was held
     * @param {Array<number>} deducted - of one share of each lot, of deductedOf() in tranches.js
     * @param {number} taxedPart - of a gain: 0.7 for an equity fund
     * @returns {number|null} below zero for a loss; null: a figure is missing
     */
    function taxableOf(sale, deducted, taxedPart) {
        if (!sale.isCovered || sale.proceeds === null || sale.lots.some((lot) => lot.cost === null)) {
            return null;
        }
        const gain = sale.lots.reduce(
            (sum, lot, index) => sum + (sale.proceeds - lot.cost - deducted[index]) * lot.shares, 0
        );
        return gain * taxedPart;
    }

    return { taxableOf: taxableOf };
})();
