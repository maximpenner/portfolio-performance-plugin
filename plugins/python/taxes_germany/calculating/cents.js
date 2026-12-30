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

    return { NOTHING: NOTHING, round: round, sumOf: sumOf };
})();
