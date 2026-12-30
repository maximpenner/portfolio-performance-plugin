/*
 * The best sale in whole shares. The numbers of best_sale.js have decimals,
 * and few banks sell parts of a share.
 *
 * Only figures in, figures out: nothing here knows the page.
 */
window.ppTaxWholeShares = (function () {
    'use strict';

    const saleOf = window.ppTaxSale.saleOf;

    /** What the arithmetic may leave of an amount of money: far less than a cent. */
    const ROUNDING = 1e-6;

    /**
     * Rounds up, so that the cash is reached. A share that is then not
     * needed stays, the most expensive first. A security that is sold
     * completely goes with the part of a share that is held of it.
     *
     * @param {Array<object>} positions - as for saleOf() in sale.js
     * @param {Array<number>} shares - to sell of each security, with decimals
     * @param {number} cash - what is to be left after tax
     * @param {number} taxRate - 0.26375 for 26.375 %
     * @param {object} year - the bank so far in the year of the sale, as for saleOf()
     * @returns {Array<number>} the shares to sell of each security
     */
    function wholeShares(positions, shares, cash, taxRate, year) {
        const result = positions.map(function (position, index) {
            const held = position.tranches.reduce((total, tranche) => total + tranche.shares, 0);
            return Math.min(Math.ceil(shares[index]), held);
        });

        const byPrice = positions
            .map((_, index) => index)
            .sort((first, second) => positions[second].price - positions[first].price);

        byPrice.forEach(function (index) {
            function isEnough(number) {
                const fewer = result.slice();
                fewer[index] = number;
                return saleOf(positions, fewer, taxRate, year).paidOut >= cash - ROUNDING;
            }

            let enough = Math.ceil(result[index]) - 1;
            // mostly not a single share can stay
            if (enough < 0 || !isEnough(enough)) {
                return;
            }

            // the fewest that are enough, found by halving: each share more pays out more
            let tooFew = -1;
            while (enough - tooFew > 1) {
                const middle = Math.floor((tooFew + enough) / 2);
                if (isEnough(middle)) {
                    enough = middle;
                } else {
                    tooFew = middle;
                }
            }
            result[index] = enough;
        });
        return result;
    }

    return { wholeShares: wholeShares };
})();
