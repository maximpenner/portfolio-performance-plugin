/*
 * What a sale of shares out of one securities account brings: which tranches
 * it takes, first in, first out for each security, and the gain and the tax
 * of it, with the loss pots of the bank, its exemption order, and what it taxed
 * in the same year.
 * It depends on what is entered in the page, so it runs in the page.
 *
 * Only figures in, figures out: nothing here knows the page. No amount is
 * rounded either; that is done where a figure is written.
 */
window.ppTaxSale = (function () {
    'use strict';

    const lossPots = window.ppTaxLossPots;

    const FIGURES = ['sold', 'left', 'proceeds', 'deducted', 'gain', 'taxable'];

    function sum(entries, field) {
        return entries.reduce(function (total, entry) {
            return total + entry[field];
        }, 0);
    }

    /** What the sale of one share of a tranche gains, before a part of it is free of tax. */
    function gainOf(position, tranche) {
        return position.price - tranche.buyPrice - tranche.deducted;
    }

    /** The part of this gain that counts for the tax. */
    function taxableOf(position, tranche) {
        return gainOf(position, tranche) * position.taxedPart;
    }

    /** The oldest shares of one security, taken tranche by tranche. */
    function partsOf(position, shares) {
        let remaining = Math.max(0, shares);

        return position.tranches.map(function (tranche) {
            const sold = Math.min(tranche.shares, remaining);
            remaining -= sold;

            return {
                sold: sold,
                left: tranche.shares - sold,
                proceeds: sold * position.price,
                deducted: sold * tranche.deducted,
                gain: sold * gainOf(position, tranche),
                taxable: sold * taxableOf(position, tranche),
            };
        });
    }

    /** What is taxed in a year that ends with these pots: the exemption order covers what the losses leave. */
    function taxedIn(year, pots) {
        return Math.max(0, pots.taxed - year.order);
    }

    /**
     * The sale of a number of shares of each security.
     *
     * @param {Array<{price: number, isCompanyShare: boolean, taxedPart: number, tranches: Array<{shares: number,
     *        buyPrice: number, deducted: number}>}>} positions - the securities of one securities account: the
     *        price of one share now, whether it is the share of a company (and not of a fund, for example),
     *        the part of a gain or a loss that counts for the tax, 0.7 for an equity fund and 1 for most
     *        others, and the tranches in the order in which they are sold. Of one share of a tranche: the buy
     *        price, and what is deducted from the gain besides it, for example the Vorabpauschale of a fund
     *        that were taxed before. All in one currency
     * @param {Array<number>} shares - to sell of each security; more than are held sells all
     * @param {number} taxRate - 0.26375 for 26.375 %
     * @param {{carried: object, gains: object, isAbroad: boolean, order: number}} year - the bank so far in the year
     *        of the sale, of yearsOf() in loss_pots.js; and the exemption order the sale counts with for the whole
     *        year: of the page "orderForSale" of banksOf() in banks.js
     * @returns {{positions: Array<object>, proceeds: number, deducted: number, gain: number, taxable: number,
     *        exempted: number, taxed: number, tax: number, refund: number, paidOut: number, company: number,
     *        other: number, order: number}} positions has one entry per security: sold, left, proceeds, deducted, gain
     *        and taxable, and in "parts" the same for each of its tranches. The rest is the sale as a whole: what the
     *        exemption order covers of it, below zero if a loss frees a part of it again; by how much more is taxed in
     *        the year, below zero if a loss lowers what was taxed in it before; the tax on the sale; the tax of the
     *        year that comes back instead, which is no part of what is paid out, because it can take until the tax
     *        return; what is paid out after the tax; and what is left afterwards of the losses in the two pots and of
     *        the exemption order
     */
    function saleOf(positions, shares, taxRate, year) {
        const sales = positions.map(function (position, index) {
            const parts = partsOf(position, shares[index]);
            const sale = { parts: parts };

            FIGURES.forEach(function (figure) {
                sale[figure] = sum(parts, figure);
            });
            return sale;
        });

        const proceeds = sum(sales, 'proceeds');
        const taxable = sum(sales, 'taxable');
        const company = sum(sales.filter((_, index) => positions[index].isCompanyShare), 'taxable');
        const before = lossPots.setOff(year.carried, year.gains, year.isAbroad);
        const after = lossPots.setOff(year.carried, {
            company: year.gains.company + company, other: year.gains.other + taxable - company,
        }, year.isAbroad);
        const taxed = taxedIn(year, after) - taxedIn(year, before);
        const tax = Math.max(0, taxed) * taxRate;

        return {
            positions: sales,
            proceeds: proceeds,
            deducted: sum(sales, 'deducted'),
            gain: sum(sales, 'gain'),
            taxable: taxable,
            exempted: after.taxed - before.taxed - taxed,
            taxed: taxed,
            tax: tax,
            refund: Math.max(0, -taxed) * taxRate,
            paidOut: proceeds - tax,
            company: after.company,
            other: after.other,
            order: Math.max(0, year.order - after.taxed),
        };
    }

    return { saleOf: saleOf, taxableOf: taxableOf };
})();
