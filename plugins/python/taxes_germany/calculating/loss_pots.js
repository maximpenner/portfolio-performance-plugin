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
 * What the losses cover of a gain can be entered. So much is then taken from the
 * pots for this gain, whatever else happens in the year, and the rest of it is
 * taxed. Everything else is calculated with what is left.
 *
 * Each securities account has pots of its own, also one abroad: a loss lowers
 * no gain at another account. A bank abroad takes no tax, so its year is set off
 * with the tax return, which is made after it: the losses of the year come first.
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
     * What setOff() taxes of the gains, apart for both kinds: without it the same losses are left, and nothing is
     * taxed.
     *
     * @param {{company: number, other: number}} carried
     * @param {{company: number, other: number}} gains
     * @returns {{company: number, other: number}}
     */
    function taxedOf(carried, gains) {
        const company = Math.max(0, gains.company - carried.company);
        const other = gains.other - carried.other;
        // other losses that are left lower the gains on shares of companies
        return other >= 0 ? { company: company, other: other } : { company: Math.max(0, company + other), other: 0 };
    }

    /**
     * A year, one event after the other.
     *
     * @param {{company: number, other: number}} carried - the losses of the years before
     * @param {Array<{isCompanyShare: boolean, taxable: (number|null), entered: (number|undefined)}>} events - in their
     *        order. taxable: a gain or a loss as far as it counts for the tax, null if it is not known. entered: what
     *        the losses cover of a gain, at most all of it; no number: what is calculated
     * @param {boolean} isAbroad - set off with the tax return
     * @returns {{steps: Array<object>, gains: {company: number, other: number}, taxed: number, company: number,
     *        other: number, overused: number}} The steps are the events, each with its "change" of both pots together,
     *        below zero if losses were used; with what is "taxed" of it, below zero if a tax comes back; and with the
     *        pots after it, "company" and "other", which still have what is entered for a later step. The
     *        rest is the year as a whole. gains: what setOff() is called with for the pots at the end, which is
     *        everything but the taxed rest of a gain something is entered for. overused: by how much the entries are
     *        more than all the losses there are
     */
    function yearOf(carried, events, isAbroad) {
        const potOf = (event) => (event.isCompanyShare ? 'company' : 'other');
        const enteredOf = (event) => (typeof event.entered === 'number' && event.taxable > 0
            ? Math.min(Math.max(0, event.entered), event.taxable) : undefined);

        // What is entered is covered from the start of the year, so that nothing before it uses these losses.
        // "reserved" has that, the losses so far, and what a loss covered later: all that is not taxed for sure
        const reserved = { company: 0, other: 0 };
        events.filter((event) => enteredOf(event) !== undefined).forEach(function (event) {
            reserved[potOf(event)] += enteredOf(event);
        });
        const gains = Object.assign({}, reserved);
        // what is entered for the steps still to come
        const ahead = Object.assign({}, reserved);
        // the rest of the gains something is entered for: taxed, and no part of the gains until a later loss covers it
        const apart = { company: 0, other: 0 };
        // what is entered beyond the losses so far is taxed for no step
        const missing = () => setOff(carried, reserved, isAbroad).taxed;
        let state = setOff(carried, gains, isAbroad);
        let shown = 0;

        /**
         * What a loss puts into a pot first covers what was taxed apart: other losses every gain, those on company
         * shares only gains on such shares.
         *
         * @param {{company: number, other: number}} before - the pots before the loss
         * @returns {number} how much is covered, so that its tax comes back
         */
        function covering(before) {
            const after = setOff(carried, gains, isAbroad);
            let covered = 0;

            [['company', 'company'], ['other', 'other'], ['other', 'company']].forEach(function ([pot, kind]) {
                const back = Math.min(Math.max(0, after[pot] - before[pot]), apart[kind]);
                apart[kind] -= back;
                reserved[kind] += back;
                gains[kind] += back;
                before[pot] += back;
                covered += back;
            });
            return covered;
        }

        /** The pots after a step. They still have what is entered for a later one, as far as there are losses. */
        function potsNow() {
            const taxed = taxedOf(carried, gains);
            // what is entered so far, then also what is entered for later gains on shares of companies, then all
            const so = { company: reserved.company - ahead.company, other: reserved.other - ahead.other };
            const lacks = [so, { company: reserved.company, other: so.other }, reserved].map(
                (entered) => setOff(carried, entered, isAbroad).taxed
            );
            // of what is entered for later, only what there are losses for
            return setOff(carried, {
                company: gains.company - taxed.company - (ahead.company - (lacks[1] - lacks[0])),
                other: gains.other - taxed.other - (ahead.other - (lacks[2] - lacks[1])),
            }, isAbroad);
        }

        const steps = events.map(function (event) {
            const taxable = event.taxable || 0;
            const pot = potOf(event);
            const entered = enteredOf(event);
            let taxed;

            if (entered !== undefined) {
                ahead[pot] -= entered;
                apart[pot] += taxable - entered;
                taxed = taxable - entered;
            } else {
                const before = state;
                let back = 0;

                gains[pot] += taxable;
                if (taxable < 0) {
                    reserved[pot] += taxable;
                    back = covering({ company: before.company, other: before.other });
                }
                state = setOff(carried, gains, isAbroad);
                taxed = state.taxed - missing() - shown - back;
                shown += taxed + back;
            }

            const pots = potsNow();

            return Object.assign({}, event, {
                change: taxed - taxable,
                taxed: taxed,
                company: pots.company,
                other: pots.other,
            });
        });

        return Object.assign({ steps: steps, gains: gains }, state, {
            taxed: sumOf(steps, (step) => step.taxed),
            overused: missing(),
        });
    }

    /**
     * The events of a year in the order in which they are set off.
     *
     * @param {number} external - the losses from elsewhere: they count from its start
     */
    function inOrder(events, portfolio, external, isAbroad) {
        const first = external === 0 ? [] : [{
            kind: 'external', portfolio: portfolio, isCompanyShare: false, taxable: -external,
        }];
        // A tax return is made after the year: all its losses lower the gains from the first one on, so no tax has
        // to come back
        return first.concat(!isAbroad ? events : events.filter((event) => event.taxable < 0).concat(
            events.filter((event) => !(event.taxable < 0))
        ));
    }

    function sumOf(items, amountOf) {
        return items.reduce((sum, item) => sum + amountOf(item), 0);
    }

    /**
     * All years of a securities account, one after the other.
     *
     * @param {{portfolio: string, from: number, enteredOf: function(number): object}} account - from: the first year.
     *        enteredOf: what is entered for a year: "company" and "other", the losses it starts with, undefined for
     *        those the year before left; and "external", the losses from elsewhere, which count from its start as
     *        other losses
     * @param {number} to - the last year
     * @param {Array<{year: number}>} events - of this account, by day, see yearOf()
     * @param {boolean} isAbroad - set off with the tax return
     * @returns {Array<object>} of yearOf() for each year, and besides: the "year", the "portfolio", what the year
     *        before "left", what was "carried" into it, the "external" losses, and "isAbroad"
     */
    function yearsOf(account, to, events, isAbroad) {
        const years = [];
        let left = { company: 0, other: 0 };

        for (let year = account.from; year <= to; year++) {
            const entered = account.enteredOf(year);
            const carried = {
                company: entered.company === undefined ? left.company : entered.company,
                other: entered.other === undefined ? left.other : entered.other,
            };
            const own = inOrder(
                events.filter((event) => event.year === year), account.portfolio, entered.external, isAbroad
            );

            years.push(Object.assign(yearOf(carried, own, isAbroad), {
                year: year,
                portfolio: account.portfolio,
                left: left,
                carried: carried,
                external: entered.external,
                isAbroad: isAbroad,
            }));
            left = { company: years[years.length - 1].company, other: years[years.length - 1].other };
        }
        return years;
    }

    return { net: net, setOff: setOff, yearOf: yearOf, yearsOf: yearsOf };
})();
