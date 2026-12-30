/*
 * What is entered in the page, in the form in which Portfolio Performance
 * keeps it for a file: reads it, and changes it. "Keeping what is entered" in
 * docs/api/plugin.md says how it is kept, "What is entered" in
 * docs/taxes-germany.md of this plugin what each entry is for:
 *
 *   {
 *     fundTypes:       { <security>: type },
 *     abroad:          { <securities account>: true },
 *     taxRate:         percent,
 *     baseRates:       { <year>: percent },
 *     lossPots:        { <bank in a year>: { company: amount, other: amount, external: amount } },
 *     exemptionOrders: { <row or bank in a year>: amount },
 *     countedLumpSums: { <row>: amount },
 *     taxTransactions: { <row>: [<payment>, ...] },
 *     taxAmounts:      { <row>: { <payment>: amount } },
 *     removedTaxes:    { <row>: [<payment>, ...] },
 *     transfers:       { <transfer>: { <purchase>: shares } },
 *     deliveries:      { <delivery>: { from: <delivery> } or { on: day, cost: amount, lumpSums: amount } },
 *     remarks:         { <row, bank in a year or payment>: text }
 *   }
 *
 * A row is a security in a securities account at the end of a year, "Row.id"
 * in lump_sum.py. A bank in a year is a securities account in Germany, or all
 * banks abroad, see potsId() below. Everything else is the uuid of Portfolio
 * Performance. Of an exemption order, a row has what was used for it, and a
 * bank the whole amount for the year, which only the Sale Optimizer takes.
 *
 * "transfers", "deliveries" and "baseRates" are read by arrangements.py too:
 * Python calculates with them. The Sale Optimizer adds entries of its own.
 *
 * Nothing here knows the page.
 *
 * @param {object} data - what Python wrote into the page
 * @param {object} entered - what is kept for the file; changed in place
 */
window.ppTaxEntries = function (data, entered) {
    'use strict';

    /** What is kept under a name: an object, also if there is nothing yet, or something else. */
    function under(parent, name) {
        const kept = parent[name];
        return kept && typeof kept === 'object' && !Array.isArray(kept) ? kept : (parent[name] = {});
    }

    const types = under(entered, 'fundTypes');
    const abroad = under(entered, 'abroad');
    const baseRates = under(entered, 'baseRates');
    const pots = under(entered, 'lossPots');
    const orders = under(entered, 'exemptionOrders');
    const counted = under(entered, 'countedLumpSums');
    const byHand = under(entered, 'taxTransactions');
    const amounts = under(entered, 'taxAmounts');
    const removed = under(entered, 'removedTaxes');
    const transfers = under(entered, 'transfers');
    const deliveries = under(entered, 'deliveries');
    const remarks = under(entered, 'remarks');

    const rowsById = new Map(data.rows.map((row) => [row.id, row]));
    const payments = new Map(data.payments.map((payment) => [payment.id, payment]));

    /** An amount that can be kept; undefined for anything else. */
    function amountIn(entries, name) {
        const value = entries[name];
        return typeof value === 'number' && isFinite(value) ? value : undefined;
    }

    /** Keeps a value, or takes the entry out if there is none: null. */
    function put(entries, name, value) {
        if (value === null) {
            delete entries[name];
        } else {
            entries[name] = value;
        }
    }

    function listIn(entries, name) {
        return Array.isArray(entries[name]) ? entries[name] : [];
    }

    function addTo(entries, name, value) {
        if (!listIn(entries, name).includes(value)) {
            entries[name] = listIn(entries, name).concat(value);
        }
    }

    function takeFrom(entries, name, value) {
        const left = listIn(entries, name).filter((other) => other !== value);
        put(entries, name, left.length > 0 ? left : null);
    }

    // ------------------------------------------- securities and accounts

    /** The type of a security: what was chosen, else the default. */
    function typeOf(security) {
        const isKnown = Object.prototype.hasOwnProperty.call(data.types, types[security]);
        return isKnown ? types[security] : data.defaultType;
    }

    function setType(security, type) {
        put(types, security, type);
    }

    /** The bank takes no German tax. A bank is in Germany as long as nothing else is chosen. */
    function isAbroad(portfolio) {
        return abroad[portfolio] === true;
    }

    function setAbroad(portfolio, is) {
        put(abroad, portfolio, is ? true : null);
    }

    /**
     * The name of a bank in a year, and so of its loss pots: account_id() and abroad_id() in figures.py.
     *
     * @param {string|null} portfolio - null: the tax return, for all banks abroad
     */
    function potsId(year, portfolio) {
        return portfolio === null ? 'abroad/' + year : year + '/' + portfolio;
    }

    /**
     * What is entered for the loss pots of a year.
     *
     * @returns {{company: (number|undefined), other: (number|undefined), external: number}} the losses with which the
     *        year starts, undefined for what the year before left; and the losses of the year from elsewhere
     */
    function potsOf(id) {
        const entry = pots[id] || {};
        const enteredAs = (name) => (amountIn(entry, name) >= 0 ? entry[name] : undefined);

        return {
            company: enteredAs('company'),
            other: enteredAs('other'),
            external: enteredAs('external') || 0,
        };
    }

    /**
     * @param {string} name - as potsOf() names it
     * @param {number|null} amount - null: nothing is entered
     */
    function setPot(id, name, amount) {
        const entry = under(pots, id);
        put(entry, name, amount);
        if (Object.keys(entry).length === 0) {
            delete pots[id];
        }
    }

    // ------------------------------------------------------------ rates

    function isTaxPercent(percent) {
        return percent >= 0 && percent < 100;
    }

    /** The tax rate that is entered, in percent; undefined for no entry. */
    function taxPercent() {
        const percent = amountIn(entered, 'taxRate');
        return isTaxPercent(percent) ? percent : undefined;
    }

    /** @param {number|null} percent - null: the usual one */
    function setTaxPercent(percent) {
        put(entered, 'taxRate', percent);
    }

    /** The one that counts for every tax: 0.26375 for 26.375 %. */
    function taxRate() {
        const percent = taxPercent();
        return percent === undefined ? data.taxRate : percent / 100;
    }

    /** What is entered for a year whose base rate is not known, in percent; undefined for no entry. */
    function baseRateOf(year) {
        return amountIn(baseRates, year);
    }

    function setBaseRate(year, percent) {
        put(baseRates, year, percent);
    }

    // ------------------------------------------------------------ a row

    /** What counts in place of the calculated Vorabpauschale: 0 for none, undefined for no entry. */
    function countedOf(row) {
        return amountIn(counted, row);
    }

    function setCounted(row, amount) {
        put(counted, row, amount);
    }

    // -------------------------------------------------- exemption order

    /** @param {string} name - of a row, or of a bank in a year; 0 without an entry */
    function orderOf(name) {
        return Math.max(0, amountIn(orders, name) || 0);
    }

    function setOrder(name, amount) {
        put(orders, name, amount);
    }

    /**
     * An "order" beside the losses of a bank in a year is its whole exemption order. It is kept with the others, and
     * given to the rows of this year that have none, one after the other, each as far as it is taxable.
     */
    function moveOrdersOfPots() {
        const bankOf = (row) => potsId(row.receivedIn, isAbroad(row.portfolio) ? null : row.portfolio);
        const isEntered = (row) => amountIn(orders, row.id) !== undefined;

        Object.keys(pots).filter((id) => amountIn(pots[id] || {}, 'order') !== undefined).forEach(function (id) {
            const rows = data.rows.filter((row) => bankOf(row) === id);
            let left = pots[id].order - rows.reduce((sum, row) => sum + orderOf(row.id), 0);

            setOrder(id, pots[id].order);
            setPot(id, 'order', null);
            rows.filter((row) => !isEntered(row)).forEach(function (row) {
                const taxFree = data.types[typeOf(row.security)].taxFree;
                const counts = countedOf(row.id) === undefined ? row.lumpSum : countedOf(row.id);
                const taxable = taxFree === null ? 0 : Math.round(counts * (1 - taxFree) * 100) / 100;
                const amount = Math.min(left, taxable);

                if (amount > 0) {
                    setOrder(row.id, amount);
                    left -= amount;
                }
            });
        });
    }
    moveOrdersOfPots();

    // --------------------------------------------------------- payments

    /** The payments entered by hand, each with its rows: those that are in the file. */
    function rowsByPayment() {
        const found = {};

        Object.keys(byHand).filter((row) => rowsById.has(row)).forEach(function (row) {
            listIn(byHand, row).forEach(function (payment) {
                (found[payment] || (found[payment] = [])).push(row);
            });
        });
        return found;
    }

    /** What was entered as the part of a payment that was for a row; undefined for no entry. */
    function amountOf(row, payment) {
        return amounts[row] ? amountIn(amounts[row], payment) : undefined;
    }

    /**
     * What a payment says itself, as assignment.py wrote it; null if it says nothing. Without a year in its note
     * that depends on the bank: with a tax return the tax is paid a year later than by a bank in Germany.
     */
    function readingOf(payment) {
        const isRowAbroad = (row) => isAbroad(rowsById.get(row).portfolio);
        const known = payments.get(payment);
        const inGermany = known ? known.assignment : null;
        const withReturn = known ? known.assignmentAbroad : null;

        if (!withReturn) {
            return inGermany;
        }
        const isPaidAbroad = withReturn.rows.some(isRowAbroad)
            || (inGermany.rows.length > 0 && inGermany.rows.every(isRowAbroad));
        return isPaidAbroad ? withReturn : inGermany;
    }

    /**
     * What a payment was for if nothing is entered by hand.
     *
     * @returns {{isNamed: boolean, rows: Array<string>}} the rows it names, or may be for if "isNamed" is false:
     *        without those it was removed from
     */
    function saidBy(payment) {
        const said = readingOf(payment);
        return {
            isNamed: said !== null && said.isNamed,
            rows: said === null ? [] : said.rows.filter((row) => !listIn(removed, row).includes(payment)),
        };
    }

    function setAmount(row, payment, amount) {
        const ofRow = under(amounts, row);
        put(ofRow, payment, amount);
        if (Object.keys(ofRow).length === 0) {
            delete amounts[row];
        }
    }

    /**
     * Notes that a payment was for a row.
     *
     * @param {number|null} amount - the part of it; null if that is to be calculated
     */
    function add(row, payment, amount) {
        addTo(byHand, row, payment);
        setAmount(row, payment, amount);
        takeFrom(removed, row, payment);
    }

    /**
     * Notes how much of a payment was for one of its rows. A payment that was assigned automatically is one by
     * hand from then on, for all of its rows, until none of them has an amount of its own any more.
     *
     * @param {Array<string>} rows - all it is assigned to now
     * @param {number|null} amount - null: calculated again
     */
    function setPart(row, payment, rows, amount) {
        rows.forEach(function (other) {
            const kept = amountOf(other, payment);
            add(other, payment, other === row ? amount : kept === undefined ? null : kept);
        });

        const said = saidBy(payment);
        const isAsSaid = said.isNamed && said.rows.length === rows.length
            && rows.every((other) => said.rows.includes(other) && amountOf(other, payment) === undefined);
        if (isAsSaid) {
            rows.forEach((other) => takeFrom(byHand, other, payment));
        }
    }

    /** Notes that a payment was not for a row, also if it says so itself. */
    function remove(row, payment) {
        takeFrom(byHand, row, payment);
        setAmount(row, payment, null);

        if (saidBy(payment).rows.includes(row)) {
            addTo(removed, row, payment);
        }
    }

    // ------------------------------------------- deliveries, transfers

    function deliveryOf(delivery) {
        const entry = deliveries[delivery];
        return entry && typeof entry === 'object' ? entry : {};
    }

    /** @param {object|null} entry - null: it counts as a purchase of its day */
    function setDelivery(delivery, entry) {
        put(deliveries, delivery, entry);
    }

    /** How many shares of a purchase a transfer took; undefined for no entry. */
    function takenOf(transfer, purchase) {
        return transfers[transfer] ? amountIn(transfers[transfer], purchase) : undefined;
    }

    function setTaken(transfer, purchase, shares) {
        const ofTransfer = under(transfers, transfer);
        put(ofTransfer, purchase, shares);
        if (Object.keys(ofTransfer).length === 0) {
            delete transfers[transfer];
        }
    }

    // ---------------------------------------------------------- remarks

    /** What was noted beside a line of the page; empty without a remark. */
    function remarkOf(line) {
        return typeof remarks[line] === 'string' ? remarks[line] : '';
    }

    function setRemark(line, text) {
        put(remarks, line, text.trim() || null);
    }

    // ------------------------------------------- what fits no longer

    /**
     * The entries whose row or transaction is not in the file any more.
     *
     * @returns {Array<{entries: object, name: string, payment: (string|undefined)}>} "payment" if only this one of
     *        the row is gone
     */
    function gone() {
        const sources = new Map(data.arrivals.map((arrival) => [arrival.id, arrival.sources]));
        const choices = new Map(data.departures.map((departure) => [departure.id, departure.choices]));
        const known = new Set();
        Object.keys(data.firstYears).forEach(function (portfolio) {
            for (let year = data.firstYears[portfolio]; year <= data.year; year++) {
                known.add(potsId(year, portfolio)).add(potsId(year, null));
            }
        });
        const found = [];

        Object.keys(pots).filter((id) => !known.has(id)).forEach(function (id) {
            found.push({ entries: pots, name: id });
        });

        Object.keys(remarks).filter((line) => !known.has(line) && !rowsById.has(line) && !payments.has(line))
            .forEach((line) => found.push({ entries: remarks, name: line }));

        Object.keys(orders).filter((name) => !known.has(name) && !rowsById.has(name))
            .forEach((name) => found.push({ entries: orders, name: name }));

        [counted, byHand, amounts, removed].forEach(function (entries) {
            Object.keys(entries).filter((row) => !rowsById.has(row)).forEach(function (row) {
                found.push({ entries: entries, name: row });
            });
        });
        Object.keys(byHand).filter((row) => rowsById.has(row)).forEach(function (row) {
            listIn(byHand, row).filter((payment) => !payments.has(payment)).forEach(function (payment) {
                found.push({ entries: byHand, name: row, payment: payment });
            });
        });
        Object.keys(deliveries).forEach(function (delivery) {
            const from = deliveryOf(delivery).from;

            if (!sources.has(delivery) || (from !== undefined && !sources.get(delivery).includes(from))) {
                found.push({ entries: deliveries, name: delivery });
            }
        });
        Object.keys(transfers).forEach(function (transfer) {
            const ofTransfer = under(transfers, transfer);

            if (!choices.has(transfer)) {
                found.push({ entries: transfers, name: transfer });
                return;
            }
            Object.keys(ofTransfer).filter((purchase) => !choices.get(transfer).includes(purchase))
                .forEach((purchase) => found.push({ entries: ofTransfer, name: purchase }));
        });
        return found;
    }

    /** Takes these entries out. */
    function forgetGone() {
        gone().forEach(function (entry) {
            if (entry.payment === undefined) {
                delete entry.entries[entry.name];
            } else {
                takeFrom(byHand, entry.name, entry.payment);
                setAmount(entry.name, entry.payment, null);
            }
        });
    }

    return {
        typeOf: typeOf,
        setType: setType,
        isAbroad: isAbroad,
        setAbroad: setAbroad,
        potsId: potsId,
        potsOf: potsOf,
        setPot: setPot,
        isTaxPercent: isTaxPercent,
        taxPercent: taxPercent,
        setTaxPercent: setTaxPercent,
        taxRate: taxRate,
        baseRateOf: baseRateOf,
        setBaseRate: setBaseRate,
        countedOf: countedOf,
        setCounted: setCounted,
        orderOf: orderOf,
        setOrder: setOrder,
        rowsByPayment: rowsByPayment,
        amountOf: amountOf,
        readingOf: readingOf,
        saidBy: saidBy,
        add: add,
        setPart: setPart,
        remove: remove,
        deliveryOf: deliveryOf,
        setDelivery: setDelivery,
        takenOf: takenOf,
        setTaken: setTaken,
        remarkOf: remarkOf,
        setRemark: setRemark,
        gone: gone,
        forgetGone: forgetGone,
    };
};
