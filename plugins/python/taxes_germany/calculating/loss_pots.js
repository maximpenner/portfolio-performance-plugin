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
 * Accounts abroad are in one tax return: a loss at one of them also lowers the
 * gains at the others. Each still has pots of its own, which are parts of those
 * of the tax return.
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
    function inOrder(events, accounts, isAbroad) {
        const all = events.concat(accounts.filter((account) => account.external !== 0).map((account) => ({
            kind: 'external', portfolio: account.portfolio, isCompanyShare: false, taxable: -account.external,
        })));
        // They count at the end of the year. A tax return is made after it: all losses lower the gains from the first
        // one on, so no tax has to come back
        return !isAbroad ? all : all.filter((event) => event.taxable < 0).concat(
            all.filter((event) => !(event.taxable < 0))
        );
    }

    function sumOf(items, amountOf) {
        return items.reduce((sum, item) => sum + amountOf(item), 0);
    }

    /**
     * Divides what is left in a pot that several accounts have together. Each uses its own losses first; what the
     * others need besides, they take from what is left of all, in proportion.
     *
     * @param {number} total - what is left of all together
     * @param {Array<{alone: number, brought: number}>} accounts - alone: what the account would have left if there was
     *        no other. brought: its losses before any was used, so never less
     * @returns {Array<number>} together the total
     */
    function divided(total, accounts) {
        const alone = sumOf(accounts, (account) => account.alone);
        if (total <= alone) {
            return accounts.map((account) => (alone === 0 ? 0 : account.alone * (total / alone)));
        }
        // A loss of another account took the place of losses in this pot: these are given back
        const used = sumOf(accounts, (account) => account.brought) - alone;
        const back = used > 0 ? Math.min(1, (total - alone) / used) : 0;
        return accounts.map((account) => account.alone + (account.brought - account.alone) * back);
    }

    /**
     * What each of the accounts has in a year they are taxed together.
     *
     * @param {Array<{portfolio: string, left: object, carried: object, external: number}>} accounts
     * @param {object} whole - the year of all together, of yearOf()
     */
    function sharesOf(accounts, whole, isAbroad) {
        const shares = accounts.map(function (account) {
            const steps = whole.steps.filter((step) => step.portfolio === account.portfolio);
            const gainsOf = (isCompanyShare) => sumOf(
                steps.filter((step) => step.isCompanyShare === isCompanyShare), (step) => step.taxable || 0
            );
            return Object.assign({}, account, {
                steps: steps,
                gains: { company: gainsOf(true), other: gainsOf(false) },
                taxed: sumOf(steps, (step) => step.taxed),
            });
        });
        const alone = shares.map((share) => setOff(share.carried, share.gains, isAbroad));

        ['company', 'other'].forEach(function (pot) {
            divided(whole[pot], shares.map((share, place) => ({
                alone: alone[place][pot],
                brought: share.carried[pot] + Math.max(0, -share.gains[pot]),
            }))).forEach((amount, place) => { shares[place][pot] = amount; });
        });
        return shares;
    }

    /**
     * All years of a bank in Germany, or of the tax returns for all accounts abroad, one after the other.
     *
     * @param {Array<{portfolio: string, from: number, enteredOf: function(number): object}>} accounts - which are taxed
     *        together: one in Germany, or all those abroad. from: the first year. enteredOf: what is entered for a
     *        year: "company" and "other", the losses it starts with, undefined for those the year before left; and
     *        "external", the losses from elsewhere, which count at its end as other losses
     * @param {number} to - the last year
     * @param {Array<{year: number, portfolio: string}>} events - by day, see yearOf()
     * @param {boolean} isAbroad - set off with the tax return
     * @returns {Array<object>} of yearOf() for each year, and besides: the "year", what was "carried" into it, the
     *        "external" losses, "isAbroad", and the "shares": the same of each account, with its "portfolio" and what
     *        its year before "left". They add up to the year
     */
    function yearsOf(accounts, to, events, isAbroad) {
        const years = [];
        const left = {};

        for (let year = Math.min(...accounts.map((account) => account.from)); year <= to; year++) {
            const started = accounts.filter((account) => account.from <= year).map(function (account) {
                const entered = account.enteredOf(year);
                const before = left[account.portfolio] || { company: 0, other: 0 };
                return {
                    portfolio: account.portfolio,
                    year: year,
                    left: before,
                    carried: {
                        company: entered.company === undefined ? before.company : entered.company,
                        other: entered.other === undefined ? before.other : entered.other,
                    },
                    external: entered.external,
                };
            });
            const carried = {
                company: sumOf(started, (account) => account.carried.company),
                other: sumOf(started, (account) => account.carried.other),
            };
            const own = inOrder(events.filter((event) => event.year === year), started, isAbroad);
            const whole = yearOf(carried, own, isAbroad);
            const shares = sharesOf(started, whole, isAbroad);

            years.push(Object.assign(whole, {
                year: year,
                carried: carried,
                external: sumOf(started, (account) => account.external),
                isAbroad: isAbroad,
                shares: shares,
            }));
            shares.forEach((share) => { left[share.portfolio] = { company: share.company, other: share.other }; });
        }
        return years;
    }

    return { net: net, setOff: setOff, yearOf: yearOf, yearsOf: yearsOf };
})();
