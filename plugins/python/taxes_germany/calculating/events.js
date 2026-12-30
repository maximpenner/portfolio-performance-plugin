/*
 * What is owed for each sale, and for each dividend and interest of a bank
 * abroad, and how it stands. What the losses leave to be taxed says banks.js; an
 * exemption order is no part of it. Another tax can be entered: it takes the
 * place of the calculated one, and changes no loss pot.
 *
 * - A bank in Germany takes the tax with the sale. What is booked there counts as
 *   paid. A loss can bring back tax of the same year: then it is below zero.
 * - A bank abroad takes no German tax: it is paid with the tax return for the year,
 *   and is pending until a payment for it is known. A tax that is booked with such
 *   a transaction is one of the other country.
 *
 * The dividends and the interest of a bank in Germany are not among them.
 *
 * Only figures in, figures out: nothing here knows the page.
 */
window.ppTaxEvents = (function () {
    'use strict';

    const cents = window.ppTaxCents;

    const FIGURES = ['taxable', 'tax', 'paid', 'open'];

    /**
     * @param {object} data - what Python wrote into the page
     * @param {object} entries - of ppTaxEntries()
     * @param {Array<object>} banks - of banksOf() in banks.js
     * @returns {Array<object>} the sales, then the income, each in the order of the data: its "id", its "kind" ("sale"
     *        or "income") and its "place" there; "taxable" is what counts of it, "calculated" the tax on it, "tax" the
     *        one that is owed, which is the entered one if it "isEntered". null: not known. "booked" is what the bank
     *        took with it, and "openFrom" the day from which a payment is missed
     */
    function eventsOf(data, entries, banks) {
        const steps = new Map();
        banks.forEach((bank) => bank.years.forEach((year) => year.steps.forEach(function (step) {
            steps.set(step.kind + '/' + step.place, step);
        })));

        const eventOf = (kind) => function (one, place) {
            // none for a year before the flat tax: nothing is owed, whatever the bank took
            const own = steps.get(kind + '/' + place);
            const step = own || { taxable: 0, tax: 0 };
            const isKnown = step.taxable !== null;
            const calculated = isKnown ? cents.round(step.tax) : null;
            const entered = entries.owedOf(one.id);
            const isAbroad = entries.isAbroad(one.portfolio);

            return {
                id: one.id,
                kind: kind,
                place: place,
                year: one.year,
                portfolio: one.portfolio,
                security: one.security,
                isAbroad: isAbroad,
                taxable: isKnown ? cents.round(step.taxable) : null,
                calculated: calculated,
                isEntered: entered !== undefined,
                tax: entered === undefined ? calculated : entered,
                booked: isAbroad || !own ? 0 : one.booked || 0,
                // the tax return is made after its year
                openFrom: isAbroad ? (one.year + 1) + '-01-01' : one.day,
            };
        };

        return data.sales.map(eventOf('sale')).concat(
            data.income.map(eventOf('income')).filter((event) => event.isAbroad)
        );
    }

    /**
     * How the tax on it stands.
     *
     * @param {object} event - of eventsOf(), with its "payments" and all that was "paid"
     * @returns {string} "unknown": cannot be calculated; "paid"; "differs": another amount was paid; "nothing": no tax
     *        is due; "refund": a loss brings tax back, and nothing is known to have come; "pending": to be paid with
     *        the tax return, also if a part was paid; "open": a bank in Germany should have taken it
     */
    function statusOf(event) {
        if (event.tax === null) {
            return 'unknown';
        }
        // below zero is a refund, and no part of a tax
        const isLess = event.isAbroad && event.paid >= 0 && event.paid < event.tax;

        if (event.booked !== 0 || event.payments.length > 0) {
            return window.ppTaxAssignment.isAbout(event.paid, event.tax) ? 'paid' : isLess ? 'pending' : 'differs';
        }
        if (Math.abs(event.tax) < cents.NOTHING) {
            return 'nothing';
        }
        return event.tax < 0 ? 'refund' : event.isAbroad ? 'pending' : 'open';
    }

    /** What is not paid yet, or below zero what has not come back yet; null if the tax is not known. */
    function openOf(event) {
        if (event.tax === null) {
            return null;
        }
        if (event.status === 'paid' || event.tax === 0) {
            return 0;
        }
        const left = cents.round(event.tax - event.paid);
        return event.tax < 0 ? Math.min(0, left) : Math.max(0, left);
    }

    /**
     * A sale whose gain is not known is a finding of its own, see checks.js.
     *
     * @param {string} day - today, as year-month-day
     */
    function needsAttention(event, day) {
        return event.status === 'open' || event.status === 'differs'
            || (event.status === 'pending' && day >= event.openFrom)
            || (event.status === 'unknown' && event.kind === 'income');
    }

    /**
     * Adds up events. What is not known of one is left out. "open" is only what is still to be paid: a tax that is to
     * come back does not lower it, because it comes from somewhere else.
     *
     * @returns {{taxable: (number|null), tax: (number|null), paid: (number|null), open: (number|null)}} null: not known
     *        of any
     */
    function totalOf(events) {
        const total = {};

        FIGURES.forEach(function (figure) {
            total[figure] = cents.sumOf(events.map((event) => event[figure])
                .map((amount) => (figure === 'open' && amount < 0 ? 0 : amount)));
        });
        return total;
    }

    return {
        eventsOf: eventsOf,
        statusOf: statusOf,
        openOf: openOf,
        needsAttention: needsAttention,
        totalOf: totalOf,
    };
})();
