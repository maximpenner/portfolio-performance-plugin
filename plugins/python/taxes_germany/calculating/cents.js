/*
 * Amounts in cents: how they are rounded and added up, the same for everything
 * that is owed and paid.
 *
 * Only figures in, figures out: nothing here knows the page.
 */
window.ppTaxCents = (function () {
    'use strict';

    /** Less than this is written as nothing: half a cent. */
    const NOTHING = 0.005;

    /** In cents: 180 x 0.26375 is 47.475, but a little less as a binary figure. */
    const ROUNDING = 1e-6;

    /** Half a cent is one, also below zero: a tax and the same one that comes back are the same amount. */
    function round(value) {
        const cents = Math.round(Math.abs(value) * 100 + ROUNDING);
        return cents === 0 ? 0 : Math.sign(value) * cents / 100;
    }

    /** @param {Array<number|null>} amounts - null: not known, and left out. The sum is null if none is known */
    function sumOf(amounts) {
        const known = amounts.filter((amount) => amount !== null);
        return known.length === 0 ? null : known.reduce((sum, amount) => round(sum + amount), 0);
    }

    /** The solidarity surcharge on a flat tax, both in cents: what is less than a cent of it is left out. */
    function surchargeOn(flat, rates) {
        return Math.floor(flat * rates.surcharge + ROUNDING);
    }

    /**
     * The tax on an amount, as a bank takes it: the flat tax on the amount in whole cents, and the solidarity
     * surcharge on that tax without what is less than a cent of it, section 4 of the Solidarity Surcharge Act. So
     * the tax on 0.63 is 0.16 + 0.00, and not 0.63 x 26.375 % = 0.17.
     *
     * @param {number} amount - what is taxed. Below zero it is the tax that comes back, the same amount
     * @param {{flat: number, surcharge: number}} rates - 0.25 for a flat tax of 25 %, and 0.055 for a surcharge
     *        of 5.5 % of the flat tax
     */
    function taxOn(amount, rates) {
        const flat = Math.round(Math.abs(round(amount)) * rates.flat * 100 + ROUNDING);
        const tax = flat + surchargeOn(flat, rates);

        return tax === 0 ? 0 : Math.sign(amount) * tax / 100;
    }

    /**
     * The amount with this tax: taxOn() the other way round. Not every tax is that of an amount: a flat tax of
     * 0.18 has no surcharge and one of 0.19 has 0.01, so nothing is taxed with 0.19. Then it is the amount with
     * the next tax below.
     *
     * @param {number} tax - not below zero
     * @returns {number|null} not rounded; null without a flat tax: no amount has a tax then
     */
    function taxedBy(tax, rates) {
        if (!(rates.flat > 0)) {
            return null;
        }
        const wanted = Math.round(tax * 100 + ROUNDING);
        let flat = Math.floor(wanted / (1 + rates.surcharge)) + 1;

        while (flat > 0 && flat + surchargeOn(flat, rates) > wanted) {
            flat -= 1;
        }
        return flat / 100 / rates.flat;
    }

    return { NOTHING: NOTHING, round: round, sumOf: sumOf, taxOn: taxOn, taxedBy: taxedBy };
})();
