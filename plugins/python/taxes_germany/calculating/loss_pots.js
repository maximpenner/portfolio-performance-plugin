/*
 * The loss pots: which gains of a year are taxed after the losses are set off,
 * and which losses are left for the next year. Section 20 (6) and section 43a (3)
 * of the Income Tax Act, and the letter of the Federal Ministry of Finance of
 * 14 May 2025, no. 118, 212, 228, 229 and 233.
 *
 * There are two pots. Losses on shares of companies lower only gains on such
 * shares: "company". All others lower every gain, also a Vorabpauschale, a
 * dividend and interest: "other".
 *
 * A year is one whole: a loss also lowers what was taxed before it in the same
 * year, and the tax on that comes back.
 *
 * Only figures in, figures out: nothing here knows the page. Nothing is
 * rounded either; that is done where a figure is written.
 */
window.ppTaxLossPots = (function () {
    'use strict';

    /**
     * The gain that is taxed.
     *
     * @param {number} company - the gains on shares of companies, less the losses on them
     * @param {number} other - all other gains, less all other losses
     * @returns {number} below zero if other losses are left
     */
    function net(company, other) {
        return other + Math.max(0, company);
    }

    /**
     * What a year comes to, as far as it is over.
     *
     * @param {{company: number, other: number}} carried - the losses of the years before, above zero
     * @param {{company: number, other: number}} gains - of the year, less its losses, as far as they count for the tax
     * @param {boolean} isAbroad - set off with the tax return, and not by a bank
     * @returns {{taxed: number, company: number, other: number}} the gain that is taxed, and the losses that are left
     */
    function setOff(carried, gains, isAbroad) {
        const onCompanies = Math.max(0, gains.company);
        // The tax return first sets off the year itself, also other losses against gains on shares of companies.
        // A bank uses the pot for such shares before the other one
        const inYear = isAbroad ? Math.min(onCompanies, Math.max(0, -gains.other)) : 0;
        const used = Math.min(onCompanies - inYear, carried.company);
        const left = net(gains.company - carried.company, gains.other - carried.other);

        return {
            taxed: Math.max(0, left),
            company: carried.company - used + Math.max(0, -gains.company),
            other: Math.max(0, used + carried.other - onCompanies - gains.other),
        };
    }

    /**
     * A year, one event after the other.
     *
     * @param {{company: number, other: number}} carried - the losses of the years before
     * @param {Array<{isCompanyShare: boolean, taxable: (number|null)}>} events - in their order. taxable: a gain or a
     *        loss as far as it counts for the tax, null if it is not known
     * @param {boolean} isAbroad - set off with the tax return
     * @returns {{steps: Array<object>, gains: {company: number, other: number}, taxed: number, company: number,
     *        other: number}} The steps are the events, each with its "change" of both pots together, below zero if
     *        losses were used; with what is "taxed" of it, below zero if a tax comes back; and with the pots after it,
     *        "company" and "other". The rest is the year as a whole
     */
    function yearOf(carried, events, isAbroad) {
        const gains = { company: 0, other: 0 };
        let state = setOff(carried, gains, isAbroad);

        const steps = events.map(function (event) {
            const taxable = event.taxable || 0;
            const before = state;
            gains[event.isCompanyShare ? 'company' : 'other'] += taxable;
            state = setOff(carried, gains, isAbroad);
            const taxed = state.taxed - before.taxed;

            return Object.assign({}, event, {
                change: taxed - taxable,
                taxed: taxed,
                company: state.company,
                other: state.other,
            });
        });

        return Object.assign({ steps: steps, gains: gains }, state);
    }

    /** The events of a year in the order in which they are set off, with the losses from elsewhere. */
    function inOrder(events, external, isAbroad) {
        const all = external === 0 ? events : events.concat({
            kind: 'external', isCompanyShare: false, taxable: -external,
        });
        // They count at the end of the year. A tax return is made after it: all losses lower the gains from the first
        // one on, so no tax has to come back
        return !isAbroad ? all : all.filter((event) => event.taxable < 0).concat(
            all.filter((event) => !(event.taxable < 0))
        );
    }

    /**
     * All years of a bank, or of the tax returns for all banks abroad, one after the other.
     *
     * @param {number} from - the first year
     * @param {number} to - the last one
     * @param {Array<{year: number}>} events - by day, see yearOf()
     * @param {function(number): {company: (number|undefined), other: (number|undefined), external: number}} enteredOf
     *        - what is entered for a year: the losses it starts with, undefined for those the year before left; and the
     *        losses from elsewhere, which count at its end as other losses
     * @param {boolean} isAbroad - set off with the tax return
     * @returns {Array<object>} of yearOf() for each year, and besides: the "year", what the year before "left", what it
     *        was "carried" into it, the "external" losses, and "isAbroad"
     */
    function yearsOf(from, to, events, enteredOf, isAbroad) {
        const years = [];
        let left = { company: 0, other: 0 };

        for (let year = from; year <= to; year++) {
            const entered = enteredOf(year);
            const carried = {
                company: entered.company === undefined ? left.company : entered.company,
                other: entered.other === undefined ? left.other : entered.other,
            };
            const own = inOrder(events.filter((event) => event.year === year), entered.external, isAbroad);
            const result = yearOf(carried, own, isAbroad);

            years.push(Object.assign(result, {
                year: year, left: left, carried: carried, external: entered.external, isAbroad: isAbroad,
            }));
            left = { company: result.company, other: result.other };
        }
        return years;
    }

    return { net: net, setOff: setOff, yearOf: yearOf, yearsOf: yearsOf };
})();
