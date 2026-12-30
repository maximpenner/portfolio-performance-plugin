/*
 * Everything that is calculated in the page, one step after the other:
 *
 *   lump_sum/lump_sum.js     what counts of each Vorabpauschale, what an exemption order covers of it, and the tax
 *   sales.js                 what counts of the gain of each past sale
 *   banks.js, loss_pots.js   what each bank taxes, and which losses lower it
 *   events.js                what is owed for each sale, and for the income at a bank abroad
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

    function totalOfRows(rows) {
        return Object.assign(lumpSum.totalOf(rows), {
            attention: rows.filter((row) => row.needsAttention).length,
            paidFrom: assignment.sourcesOf([].concat(...rows.map((row) => row.payments))),
        });
    }

    /** Of the sales and the income of a year. */
    function totalOfEvents(some) {
        return Object.assign(events.totalOf(some), {
            attention: some.filter((event) => event.needsAttention).length,
            paidFrom: assignment.sourcesOf([].concat(...some.map((event) => event.payments))),
        });
    }

    /** Of a securities account in a year, or of all those abroad: their tax is paid at the same time. */
    function totalOfBank(rows) {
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
     *        abroad: Object<string, object>, payments: Object<string, object>, suggestions: Array<object>,
     *        positions: Array<object>, held: object, sales: Array<(number|null)>, banks: Array<object>,
     *        events: Array<object>, eventYears: Object<string, object>, returns: Object<string, object>,
     *        findings: Array<object>}}
     *        rows, positions and sales are in the order of the data. "payments" of a row are the parts of payments that
     *        were for it, see assign() in assignment.js. Its years: "year" is the one of the base rate, "receivedIn"
     *        the one of the virtual gain, if it "hasGain", and "returnPaidIn" the one in which the tax is paid with the
     *        tax return. Totals: years, accounts ("<year>/<securities account>") and abroad ("abroad/<year>", only the
     *        securities accounts there) of the rows, held of what is held now. Those of the rows and events say how
     *        many need "attention"; for "paidFrom" see sourcesOf() in assignment.js. For "sales" see taxableOf() in
     *        sales.js, for "banks" banksOf() in banks.js. The "order" of one of their years is its exemption order as a
     *        whole, for a sale in this year. "events" are the sales and the income abroad, see eventsOf() in events.js,
     *        each with its "payments", what was "paid" and "paidFrom" where, the "status", whether that
     *        "needsAttention", and what is "open". Totals of a year: "eventYears" ("events/<year>") of all, "returns"
     *        ("return/<year>") of those abroad, which are in one tax return
     */
    function calculate(data, entered) {
        const entries = window.ppTaxEntries(data, entered);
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
            }, lumpSum.countOf(row.lumpSum, counted, taxFree));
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
            Object.assign(row, lumpSum.taxOf(taxed[place], entries.orderOf(row.id), taxRate));
        });

        // what was used for each Vorabpauschale is a part of the one for the whole year, and counts also without it
        years.forEach(function (year) {
            const used = lumpSumsOf(year).reduce((sum, step) => sum + rows[step.place].exempted, 0);
            year.order = Math.max(entries.orderOf(year.id), used);
        });

        // ------------------------------------------------------ who paid what

        const taxedEvents = events.eventsOf(data, entries, banks);
        const byId = new Map(rows.concat(taxedEvents).map((one) => [one.id, one]));
        const assigned = assignment.assign(data.payments, byId, entries);

        const partsOf = new Map();
        Object.keys(assigned.payments).forEach((id) => assigned.payments[id].parts.forEach(function (part) {
            partsOf.set(part.row, (partsOf.get(part.row) || []).concat(part));
        }));

        /** What was paid for it, and how it stands. */
        function settle(one, booked) {
            one.payments = partsOf.get(one.id) || [];
            one.paid = one.payments.reduce((sum, part) => sum + part.amount, booked);
        }

        rows.forEach(function (row) {
            settle(row, 0);
            row.status = checks.statusOf(row, data.day);
            // a bank calculates with other prices: what it took is all of it, also if a few cents are missing
            row.needsAttention = checks.needsAttention(row);
            row.open = row.status === 'paid' ? 0 : lumpSum.openOf(row.tax, row.paid);
        });
        taxedEvents.forEach(function (event) {
            settle(event, event.booked);
            event.status = events.statusOf(event);
            event.needsAttention = events.needsAttention(event, data.day);
            event.open = events.openOf(event);
            event.paidFrom = assignment.sourcesOf(event.payments);
        });

        // ------------------------------------------------- what is held now

        const positions = data.positions.map(function (position) {
            const taxOf = (gain) => tranches.taxOf(gain, typeOf(position.security).taxedPart, taxRate);
            const lots = position.lots.map(function (lot) {
                const carried = tranches.carriedBy(lot, rows);
                const value = tranches.valueOf(lot, carried.perShare, position.price);
                return Object.assign(value, { tax: taxOf(value.gain) }, carried);
            });
            const total = tranches.totalOf(lots);

            // not the sum of the tranches: if all are sold, a loss on one lowers the tax on the others
            return { lots: lots, total: Object.assign(total, { tax: taxOf(total.gain) }) };
        });

        const results = {
            rows: rows,
            years: totals(rows, (row) => row.year, totalOfRows),
            accounts: totals(rows, (row) => entries.potsId(row.year, row.portfolio), totalOfBank),
            abroad: totals(rows.filter((row) => row.isAbroad), (row) => entries.potsId(row.year, null), totalOfBank),
            payments: assigned.payments,
            suggestions: assigned.suggestions,
            positions: positions,
            held: tranches.totalOf([].concat(...positions.map((position) => position.lots))),
            sales: sold,
            banks: banks,
            events: taxedEvents,
            eventYears: totals(taxedEvents, (event) => 'events/' + event.year, totalOfEvents),
            returns: totals(
                taxedEvents.filter((event) => event.isAbroad), (event) => entries.returnId(event.year), totalOfEvents
            ),
        };

        results.findings = checks.findingsOf(data, entries, results);
        return results;
    }

    return { calculate: calculate };
})();
