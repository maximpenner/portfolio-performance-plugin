/*
 * What needs attention: a Vorabpauschale or a sale without a payment, a payment without
 * its Vorabpauschale, entries that contradict each other or use more losses or more of an
 * exemption order than there is, and figures that are missing.
 * Whether the tranches add up is checked in Python, see booking.py.
 *
 * Only figures in, findings out: nothing here knows the page or has a text.
 */
window.ppTaxChecks = (function () {
    'use strict';

    /**
     * How the tax on a Vorabpauschale stands.
     *
     * @param {object} row - of results.js: with the results of taxOf() in lump_sum.js, "openFrom", "paid" and
     *        "payments"
     * @param {string} day - today, as year-month-day
     * @returns {string} "running": the year is not over; "noFund"; "unknown": cannot be calculated, whatever was paid;
     *        "zero": it was entered that none counts; "nothing": no tax is due; "later": the bank can still take the
     *        tax, or the tax return cannot be made yet; "open": no payment is known; "paid"; "differs": another amount
     *        was paid
     */
    function statusOf(row, day) {
        if (row.isPreliminary) {
            return 'running';
        }
        if (row.isFund && row.lumpSum === null) {
            return 'unknown';
        }
        if (row.payments.length > 0) {
            return window.ppTaxAssignment.isAbout(row.paid, row.tax || 0) ? 'paid' : 'differs';
        }
        if (!row.isFund) {
            return 'noFund';
        }
        if (row.tax < window.ppTaxCents.NOTHING) {
            return row.isEntered && row.counted === 0 ? 'zero' : 'nothing';
        }
        return day < row.openFrom ? 'later' : 'open';
    }

    /**
     * What is special about how a Vorabpauschale is calculated, whatever was paid for it.
     *
     * @returns {string|null} "running", "noFund", "unknown" or "zero", as for statusOf(); null: nothing
     */
    function calculationOf(row) {
        if (row.isPreliminary) {
            return 'running';
        }
        if (!row.isFund) {
            return 'noFund';
        }
        if (row.lumpSum === null) {
            return 'unknown';
        }
        return row.isEntered && row.counted === 0 ? 'zero' : null;
    }

    /** The tax on a Vorabpauschale is not settled, or contradicts what was paid. */
    function needsAttention(row) {
        return row.status === 'open' || row.status === 'unknown' || row.status === 'differs';
    }

    /**
     * @param {object} data - what Python wrote into the page
     * @param {object} entries - of ppTaxEntries()
     * @param {object} results - of calculate() in results.js, without the findings
     * @returns {Array<{kind: string}>} each with what it is about, by its place in the data: "row", "payment",
     *        "position", "sale" or "arrival"; or with a "count" of what was found; or with the "year" and the
     *        "portfolio" of a bank, null for the exemption order of all those abroad, and the "amount" that is too much
     */
    function findingsOf(data, entries, results) {
        const findings = [];

        function find(kind, about) {
            findings.push(Object.assign({ kind: kind }, about));
        }

        function isFund(security) {
            return data.types[entries.typeOf(security)].taxFree !== null;
        }

        results.rows.forEach(function (row, index) {
            const isZero = row.isEntered && row.counted === 0;

            if (row.needsAttention) {
                const isContradiction = row.status === 'differs' && (!row.isFund || isZero);
                find(!isContradiction ? row.status : isZero ? 'zeroPaid' : 'noFundPaid', { row: index });
            }
        });

        data.payments.forEach(function (payment, index) {
            const said = entries.readingOf(payment.id);
            const assigned = results.payments[payment.id];

            if (payment.amount === null && said && said.isNamed) {
                find('noRate', { payment: index });
            } else if (said && said.isNamed && said.obstacle && !assigned) {
                find(said.obstacle, { payment: index });
            } else if (assigned && payment.amount >= 0 && assigned.left < 0) {
                // not for a refund: a tax return can end with one although a tax on a Vorabpauschale is in it
                find('moreThanPaid', { payment: index });
            }
        });
        if (results.suggestions.length > 0) {
            find('suggested', { count: results.suggestions.length });
        }

        // one for each year: they are paid together, and there can be many
        const toCheck = new Map();
        results.events.filter((event) => event.needsAttention).forEach(function (event) {
            toCheck.set(event.year, (toCheck.get(event.year) || 0) + 1);
        });
        Array.from(toCheck).sort((one, other) => one[0] - other[0]).forEach(
            ([year, count]) => find('events', { year: year, count: count })
        );

        // what is entered for the lines of a year is more than the bank has
        results.banks.forEach((bank) => bank.years.forEach(function (year) {
            if (year.overused >= window.ppTaxCents.NOTHING) {
                find('lossesOverused', { year: year.year, portfolio: bank.portfolio, amount: year.overused });
            }
            // the banks abroad have one amount together: it is found once, for all of them
            if (year.hasOrder && -year.orderLeft >= window.ppTaxCents.NOTHING) {
                const owner = year.isAbroad ? null : bank.portfolio;
                find('orderOverused', { year: year.year, portfolio: owner, amount: -year.orderLeft });
            }
        }));

        const gone = entries.gone().length;
        if (gone > 0) {
            find('gone', { count: gone });
        }

        data.positions.forEach(function (position, index) {
            const years = new Set();
            position.lots.forEach((lot) => lot.underWay.forEach((year) => years.add(year)));

            if (position.lots.some((lot) => lot.cost === null)) {
                find('noCost', { position: index });
            }
            if (position.price === null) {
                find('noPrice', { position: index });
            }
            if (position.lots.some((lot) => lot.isOld) && isFund(position.security)) {
                find('before2018', { position: index });
            }
            Array.from(years).sort().forEach((year) => find('underWay', { position: index, year: year }));
        });

        results.sales.forEach(function (taxable, index) {
            if (taxable === null) {
                find('noGain', { sale: index });
            }
        });

        data.arrivals.forEach(function (arrival, index) {
            if (arrival.isLikelyMoved && Object.keys(entries.deliveryOf(arrival.id)).length === 0) {
                find('delivery', { arrival: index });
            }
        });

        return findings;
    }

    return {
        statusOf: statusOf,
        calculationOf: calculationOf,
        needsAttention: needsAttention,
        findingsOf: findingsOf,
    };
})();
