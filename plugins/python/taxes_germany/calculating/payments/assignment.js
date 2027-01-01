/*
 * Which tax was paid for what. What a tax transaction says itself about a
 * Vorabpauschale is found in Python, see assignment.py; here it is brought together
 * with what is entered by hand, and an amount for several rows is split.
 *
 * A row is what a payment can be for: a Vorabpauschale, or an event of events.js,
 * which is a sale, a dividend or interest. To an event a payment is only
 * assigned by hand. For the losses from elsewhere of a year no tax is owed.
 *
 * 1. What is entered by hand counts. A payment entered for one row is not
 *    assigned by itself to any other.
 * 2. Otherwise the payment is assigned to the rows it names itself, except
 *    those from which it was removed. Without a year in its note it is the year
 *    whose tax was due when it was booked.
 * 3. A payment that names no Vorabpauschale is only suggested, and only if its
 *    amount fits what is still open.
 *
 * Only figures in, figures out: nothing here knows the page.
 */
window.ppTaxAssignment = (function () {
    'use strict';

    const CENTS = 100;

    /** A tax that is paid may differ from the calculated one by this much, whichever is more. */
    const MOST_DIFFERENCE = 1;
    const MOST_PART = 0.1;
    /** As binary figures, 2.14 less 1.14 is a little more than 1. */
    const ROUNDING = 1e-6;

    function sum(figures) {
        return figures.reduce((total, figure) => total + figure, 0);
    }

    /**
     * Splits an amount by weights, to the cent: the parts add up to the amount.
     *
     * @param {Array<number>} weights - none is below zero; all of them zero: equal parts
     */
    function split(amount, weights) {
        const total = sum(weights);
        const cents = Math.round(amount * CENTS);
        let weight = 0;
        let given = 0;

        return weights.map(function (own) {
            // up to and with this part: what is rounded away in one part is in the next one
            weight += total > 0 ? own / total : 1 / weights.length;
            const until = Math.round(cents * weight);
            const part = until - given;
            given = until;
            return part / CENTS;
        });
    }

    /** What an amount for several rows is split by: the tax on them, else the Vorabpauschale. */
    function weightsOf(rows) {
        // below zero for a loss that brings back tax: a refund is split by it
        const taxes = rows.map((row) => Math.abs(row.tax || 0));
        return sum(taxes) > 0 ? taxes : rows.map((row) => row.lumpSum || 0);
    }

    /** The two amounts are about the same: the bank has other prices than Portfolio Performance. */
    function isAbout(amount, expected) {
        return Math.abs(amount - expected) <= Math.max(MOST_DIFFERENCE, Math.abs(expected) * MOST_PART) + ROUNDING;
    }

    /**
     * The parts of one payment. Rows with an amount of their own have that one, the others share the rest.
     *
     * @param {Array<string>} ids - of its rows
     * @returns {Array<{payment: string, account: (string|null), row: string, amount: number, how: string}>} the cash
     *        account it was booked in, and how it came to the row: "automatic", "byHand" or "taxReturn". A bank abroad
     *        takes no tax, so what is entered there was paid with the tax return
     */
    function partsOf(payment, ids, rows, entries, isByHand) {
        const own = ids.map((id) => (isByHand ? entries.amountOf(id, payment.id) : undefined));
        const sharing = ids.filter((_, index) => own[index] === undefined);
        const rest = payment.amount - sum(own.filter((amount) => amount !== undefined));
        // more was entered than was paid: nothing is left to share
        const isLeft = rest * payment.amount > 0;
        const shares = split(isLeft ? rest : 0, weightsOf(sharing.map((id) => rows.get(id))));

        return ids.map((id, index) => ({
            payment: payment.id,
            account: payment.account,
            row: id,
            amount: own[index] === undefined ? shares[sharing.indexOf(id)] : own[index],
            how: !isByHand ? 'automatic' : rows.get(id).isAbroad ? 'taxReturn' : 'byHand',
        }));
    }

    /**
     * @param {Array<{id: string, account: (string|null), amount: (number|null), assignment: (object|null)}>} payments
     *        - see payments.py; amount is null without an exchange rate
     * @param {Map<string, object>} rows - by id: results of taxOf() in lump_sum.js, and of eventsOf() in events.js
     * @param {object} entries - of ppTaxEntries()
     * @returns {{payments: Object<string, {parts: Array<object>, left: number}>,
     *        suggestions: Array<{payment: string, parts: Array<object>}>}} by the id of the payment what it was
     *        for, see partsOf(), and what is left of it: paid for something else
     */
    function assign(payments, rows, entries) {
        const byHand = entries.rowsByPayment();
        const assigned = {};
        const paid = new Map();
        const unnamed = [];

        function count(part) {
            paid.set(part.row, (paid.get(part.row) || 0) + part.amount);
        }

        payments.filter((payment) => payment.amount !== null).forEach(function (payment) {
            const said = entries.saidBy(payment.id);
            const isByHand = payment.id in byHand;

            if (!isByHand && (said.rows.length === 0 || !said.isNamed)) {
                if (said.rows.length > 0) {
                    unnamed.push({ payment: payment, rows: said.rows });
                }
                return;
            }

            const parts = partsOf(payment, isByHand ? byHand[payment.id] : said.rows, rows, entries, isByHand);
            assigned[payment.id] = {
                parts: parts,
                left: Math.round((payment.amount - sum(parts.map((part) => part.amount))) * CENTS) / CENTS,
            };
            parts.forEach(count);
        });

        // in the order of the file: the first payment that fits takes what is open
        const suggestions = [];
        unnamed.forEach(function (entry) {
            const amount = entry.payment.amount;
            const open = sum(entry.rows.map((row) => (rows.get(row).tax || 0) - (paid.get(row) || 0)));

            if (entries.readingOf(entry.payment.id).isInTime && amount > 0 && open * CENTS >= 1
                && (amount <= open || isAbout(amount, open))) {
                const parts = partsOf(entry.payment, entry.rows, rows, entries, false);
                parts.forEach(count);
                suggestions.push({ payment: entry.payment.id, parts: parts });
            }
        });

        return { payments: assigned, suggestions: suggestions };
    }

    /**
     * The cash accounts a tax was paid from: it can have several payments, also from different banks.
     *
     * @param {Array<object>} parts - see partsOf()
     * @returns {Array<{account: (string|null), amount: number, payments: Array<string>}>} each cash account once, with
     *        all that was paid from it and the ids of these payments
     */
    function sourcesOf(parts) {
        const accounts = Array.from(new Set(parts.map((part) => part.account)));

        return accounts.map(function (account) {
            const own = parts.filter((part) => part.account === account);
            return {
                account: account,
                amount: Math.round(sum(own.map((part) => part.amount)) * CENTS) / CENTS,
                // one payment can have a part for each of several rows
                payments: Array.from(new Set(own.map((part) => part.payment))),
            };
        });
    }

    /**
     * How much of a payment was for one or several rows if that is not said: what is still open of their tax. If the
     * payment is less than that, or about the same, it is all of it.
     *
     * A refund can have such a tax in it as well: a tax return that ended with one. If nothing is open, it is all of
     * the refund.
     *
     * @param {number|null} amount - what is left of the payment, below zero for a refund
     * @param {number} open - below zero for tax that has not come back yet
     */
    function likelyPart(amount, open) {
        if (open === 0) {
            return Math.min(0, amount);
        }
        const isSame = open < 0 ? amount < 0 : amount > 0;
        return isSame && (Math.abs(amount) <= Math.abs(open) || isAbout(amount, open)) ? amount : open;
    }

    /**
     * Splits what one payment was for: by the tax that is still open or, if none is, by the whole tax.
     *
     * @param {number} amount
     * @param {Array<object>} rows - of results.js
     * @returns {Array<number>} the part of each row
     */
    function splitByOpen(amount, rows) {
        // a payment is for what is owed, and a refund for what is to come back
        const open = rows.map((row) => (row.open * amount > 0 ? Math.abs(row.open) : 0));
        return split(amount, sum(open) > 0 ? open : weightsOf(rows));
    }

    return {
        assign: assign,
        sourcesOf: sourcesOf,
        likelyPart: likelyPart,
        splitByOpen: splitByOpen,
        split: split,
        isAbout: isAbout,
    };
})();
