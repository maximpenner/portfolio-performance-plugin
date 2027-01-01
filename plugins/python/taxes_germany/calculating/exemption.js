/*
 * The exemption order: what it covers of everything a bank taxes in a year. The
 * bank uses it in the order in which it taxes, on what the losses leave, until
 * nothing is left of it; see loss_pots.js for the losses. A loss that brings back
 * what was taxed before also frees the part of the order that covered it.
 *
 * What a bank used for one thing can be entered. That counts, also if it is more
 * than the order, and the rest of the order is used for everything else.
 *
 * Only figures in, figures out: nothing here knows the page.
 */
window.ppTaxExemption = (function () {
    'use strict';

    function sumOf(amounts) {
        return amounts.reduce((sum, amount) => sum + amount, 0);
    }

    /**
     * @param {Array<number>} taxed - of each step of a year, in their order: what the losses leave of it, below zero
     *        if a loss brings back what was taxed before; see yearOf() in loss_pots.js
     * @param {number} order - the amount for the whole year
     * @param {Array<number|undefined>} entered - how much of it was used for each step; no number: what is left of it.
     *        An entry counts only for a step that is taxed, and at most as far as it is
     * @returns {{exempted: Array<number>, used: number}} what the order covers of each step, below zero if a loss
     *        frees it again; and what is used of it at the end of the year, which is more than the order if more is
     *        entered for the steps
     */
    function coveredOf(taxed, order, entered) {
        const fixed = taxed.map((amount, place) => (
            typeof entered[place] !== 'number' || !(amount > 0) ? undefined : Math.min(entered[place], amount)
        ));
        // of the steps that are still to come
        let reserved = sumOf(fixed.filter((amount) => amount !== undefined));
        let used = 0;
        let total = 0;

        const exempted = taxed.map(function (amount, place) {
            let own;

            total += amount;
            if (fixed[place] !== undefined) {
                own = fixed[place];
                reserved -= own;
            } else if (amount > 0) {
                own = Math.min(Math.max(0, order - used - reserved), amount);
            } else {
                // a loss: no more stays covered than is still taxed
                own = Math.min(used, Math.max(0, total)) - used;
            }
            used += own;
            return own;
        });

        return { exempted: exempted, used: used };
    }

    return { coveredOf: coveredOf };
})();
