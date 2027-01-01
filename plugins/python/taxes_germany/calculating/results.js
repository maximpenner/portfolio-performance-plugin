/*
 * Everything that is calculated in the page, one step after the other:
 *
 *   lump_sum/lump_sum.js     what counts of each Vorabpauschale, and the tax on it
 *   sales.js                 what counts of the gain of each past sale
 *   banks.js, loss_pots.js   what each bank taxes, and which losses lower it
 *   exemption.js             what the exemption order covers of the rest
 *   events.js                what is owed for each sale, dividend and interest
 *   payments/assignment.js   which tax was paid for what
 *   tranches/tranches.js     what each tranche carries of both, and what it is worth
 *   checks.js                what needs attention
 *
 * It takes what Python wrote into the page (rendering/page_data.py) and what is
 * entered, and returns plain figures. Nothing here knows the page.
 */
window.ppTaxResults = (function () {
    'use strict';

    const lumpSum = window.ppTaxLumpSum;
    const assignment = window.ppTaxAssignment;
    const tranches = window.ppTaxTranches;
    const sales = window.ppTaxSales;
    const events = window.ppTaxEvents;
    const checks = window.ppTaxChecks;

    /** The total of all entries that have something in common, by its name. */
    function totals(entries, nameOf, totalOf) {
        const groups = {};
        entries.forEach(function (entry) {
            const name = nameOf(entry);
            (groups[name] || (groups[name] = [])).push(entry);
        });

        Object.keys(groups).forEach(function (name) {
            groups[name] = totalOf(groups[name]);
        });
        return groups;
    }

    /** Of the Vorabpauschale of a year. Those that cannot be calculated need attention where they are listed. */
    function totalOfRows(rows) {
        return Object.assign(lumpSum.totalOf(rows), {
            attention: rows.filter((row) => row.status === 'unknown').length,
        });
    }

    /** Of everything that is taxed in a year, or at a securities account in it. */
    function totalOfTaxed(some) {
        return Object.assign(events.totalOf(some), {
            attention: some.filter((one) => one.needsAttention).length,
            paidFrom: assignment.sourcesOf([].concat(...some.map((one) => one.payments))),
        });
    }

    /** Of a securities account in a year: the tax on its Vorabpauschale is paid at the same time. */
    function totalOfAccount(rows) {
        return Object.assign(totalOfRows(rows), {
            receivedIn: rows[0].receivedIn,
            returnPaidIn: rows[0].returnPaidIn,
            isAbroad: rows[0].isAbroad,
            hasGain: rows.some((row) => row.hasGain),
        });
    }

    /**
     * @param {object} data - see page_data.py
     * @param {object} entered - what is kept for the file, see parsing/entries.js
     * @returns {{rows: Array<object>, years: Object<string, object>, accounts: Object<string, object>,
     *        payments: Object<string, object>, suggestions: Array<object>, positions: Array<object>, held: object,
     *        sales: Array<(number|null)>, banks: Array<object>, orders: Object<string, object>,
     *        pots: Object<string, object>, events: Array<object>,
     *        taxedYears: Object<string, object>, taxedAccounts: Object<string, object>, findings: Array<object>}}
     *        rows, positions and sales are in the order of the data. "payments" of a row are the parts of payments that
     *        were for it, see assign() in assignment.js. Its years: "year" is the one of the base rate, "receivedIn"
     *        the one of the virtual gain, if it "hasGain", and "returnPaidIn" the one in which the tax is paid with the
     *        tax return. Totals: years and accounts ("<year>/<securities account>") of the rows, with how many of them
     *        cannot be calculated as "attention"; held of what is held now. For "sales" see taxableOf() in sales.js,
     *        for "banks" banksOf(), for "orders" ordersOf() and for "pots" potsOf() in banks.js. "events" are the
     *        sales, the income and the losses from elsewhere, see eventsOf() in events.js.
     *
     *        A row and an event have the year they are "taxedIn", their "payments", what was "paid" and "paidFrom"
     *        where, see sourcesOf() in assignment.js, the "status", whether that "needsAttention", and what is "open".
     *        "isRestCovered": the exemption order left a small rest, on which no tax is due: their "tax" is 0
     *        then. A row "isListed" with
     *        what is taxed if it has a virtual gain or a payment, and its "calculation" says what is special about it,
     *        see calculationOf() in checks.js. The totals of these rows and of the events together:
     *        "taxedYears" ("events/<year>") and "taxedAccounts" ("events/<year>/<securities account>"), with how many
     *        need "attention"
     */
    function calculate(data, entered) {
        const entries = window.ppTaxEntries(data, entered);
        // what a bank takes is calculated with the two rates, what is estimated with both in one
        const rates = entries.taxRates();
        const taxRate = entries.taxRate();

        /** What a security is; null for interest, which is taxed as a whole. */
        function typeOf(security) {
            const type = security === null ? {} : data.types[entries.typeOf(security)];
            // the part of a gain that counts for the tax
            return Object.assign({ taxedPart: 1 - (type.taxFree || 0) }, type);
        }

        // -------------------------------------------------------- what counts

        const rows = data.rows.map(function (row) {
            const taxFree = typeOf(row.security).taxFree;
            const counted = entries.countedOf(row.id);
            const isAbroad = entries.isAbroad(row.portfolio);

            return Object.assign({
                id: row.id,
                year: row.year,
                portfolio: row.portfolio,
                security: row.security,
                receivedIn: row.receivedIn,
                taxedIn: row.receivedIn,
                returnPaidIn: row.returnPaidIn,
                isAbroad: isAbroad,
                // The day from which the tax is open as long as no payment is known. A bank in Germany can take it
                // until the end of the January of the virtual gain, and a tax return is made after its year
                openFrom: isAbroad ? row.returnPaidIn + '-01-01' : row.receivedIn + '-02-01',
                countedShares: row.countedShares,
                isPreliminary: row.isPreliminary,
                isFund: taxFree !== null,
                isEntered: counted !== undefined,
                // a virtual gain, also if it was entered that it does not count. What cannot be calculated may be there
                hasGain: taxFree !== null && (row.lumpSum !== 0 || counted > 0),
            }, lumpSum.countOf(row.lumpSum, counted, taxFree, rates));
        });

        const sold = data.sales.map((sale) => sales.taxableOf(
            sale, sale.lots.map((lot) => tranches.deductedOf(lot, rows)), typeOf(sale.security).taxedPart
        ));

        // ---------------------------------- losses, exemption order, and the tax

        const banks = window.ppTaxBanks.banksOf(data, entries, typeOf, rows, sold);
        const years = [].concat(...banks.map((bank) => bank.years));
        const lumpSumsOf = (year) => year.steps.filter((step) => step.kind === 'lumpSum');

        // what the losses leave of each Vorabpauschale, by its place in the data; see yearOf() in loss_pots.js
        const taxed = [];
        years.forEach((year) => lumpSumsOf(year).forEach((step) => { taxed[step.place] = step; }));

        rows.forEach(function (row, place) {
            Object.assign(row, lumpSum.taxOf(taxed[place]));
        });

        // ------------------------------------------------------ who paid what

        const taxedEvents = events.eventsOf(data, entries, banks);
        const byId = new Map(rows.concat(taxedEvents).map((one) => [one.id, one]));
        const assigned = assignment.assign(data.payments, byId, entries);

        const partsOf = new Map();
        Object.keys(assigned.payments).forEach((id) => assigned.payments[id].parts.forEach(function (part) {
            partsOf.set(part.row, (partsOf.get(part.row) || []).concat(part));
        }));

        const suggested = new Set(
            [].concat(...assigned.suggestions.map((suggestion) => suggestion.parts.map((part) => part.row)))
        );

        /**
         * What was paid for it. If the exemption order covers all of it but a small rest, and nothing was paid, no tax
         * is due on the rest: a bank calculates with other prices, and so its order covered a little more or less.
         *
         * @param {number} booked - what the bank took with the transaction itself
         */
        function settle(one, booked) {
            const saved = one.exempted * taxRate;

            one.payments = partsOf.get(one.id) || [];
            one.paid = one.payments.reduce((sum, part) => sum + part.amount, booked);
            one.paidFrom = assignment.sourcesOf(one.payments);
            one.isRestCovered = one.payments.length === 0 && booked === 0 && !suggested.has(one.id)
                && one.exempted > 0 && one.tax > 0 && assignment.isAbout(saved, saved + one.tax);
            if (one.isRestCovered) {
                one.tax = 0;
            }
        }

        rows.forEach(function (row) {
            settle(row, 0);
            row.status = checks.statusOf(row, data.day);
            row.calculation = checks.calculationOf(row);
            // a bank calculates with other prices: what it took is all of it, also if a few cents are missing
            row.needsAttention = checks.needsAttention(row);
            row.open = row.status === 'paid' ? 0 : lumpSum.openOf(row.tax, row.paid);
            // a fund without a virtual gain owes nothing
            row.isListed = row.hasGain || row.payments.length > 0;
        });
        taxedEvents.forEach(function (event) {
            settle(event, event.booked);
            event.status = events.statusOf(event);
            event.needsAttention = events.needsAttention(event, data.day);
            event.open = events.openOf(event);
        });
        const taxedTogether = rows.filter((row) => row.isListed).concat(taxedEvents);

        // ------------------------------------------------- what is held now

        const positions = data.positions.map(function (position) {
            const taxOf = (gain) => tranches.taxOf(gain, typeOf(position.security).taxedPart, taxRate);
            const lots = position.lots.map(function (lot) {
                const carried = tranches.carriedBy(lot, rows);
                // A sale deducts nothing for a year that cannot be calculated. Here that would be a gain that looks
                // exact, so there is none
                const value = tranches.valueOf(lot, carried.isComplete ? carried.perShare : null, position.price);
                return Object.assign(value, { tax: taxOf(value.gain) }, carried);
            });
            const total = tranches.totalOf(lots);

            // not the sum of the tranches: if all are sold, a loss on one lowers the tax on the others
            return { lots: lots, total: Object.assign(total, { tax: taxOf(total.gain) }) };
        });

        const results = {
            rows: rows,
            years: totals(rows, (row) => row.year, totalOfRows),
            accounts: totals(rows, (row) => entries.potsId(row.year, row.portfolio), totalOfAccount),
            payments: assigned.payments,
            suggestions: assigned.suggestions,
            positions: positions,
            held: tranches.totalOf([].concat(...positions.map((position) => position.lots))),
            sales: sold,
            banks: banks,
            orders: window.ppTaxBanks.ordersOf(banks),
            pots: window.ppTaxBanks.potsOf(banks),
            events: taxedEvents,
            taxedYears: totals(taxedTogether, (one) => entries.eventsId(one.taxedIn), totalOfTaxed),
            taxedAccounts: totals(
                taxedTogether, (one) => entries.eventsId(entries.potsId(one.taxedIn, one.portfolio)), totalOfTaxed
            ),
        };

        results.findings = checks.findingsOf(data, entries, results);
        return results;
    }

    return { calculate: calculate };
})();
