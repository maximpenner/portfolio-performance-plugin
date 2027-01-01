/*
 * What is entered in the page, in the form in which Portfolio Performance
 * keeps it for a file: reads it, and changes it. "Keeping what is entered" in
 * docs/api/plugin.md says how it is kept, "What is entered" in
 * docs/taxes-germany.md of this plugin what each entry is for:
 *
 *   {
 *     fundTypes:       { <security>: type },
 *     abroad:          { <securities account>: true },
 *     flatTax:         percent,
 *     surcharge:       percent,
 *     baseRates:       { <year>: percent },
 *     lossPots:        { <account in a year>: { company: amount, other: amount, external: amount } },
 *     exemptionOrders: { <account in a year, row or event>: amount },
 *     coveredLosses:   { <row or event>: amount },
 *     countedLumpSums: { <row>: amount },
 *     taxTransactions: { <row or event>: [<payment>, ...] },
 *     taxAmounts:      { <row or event>: { <payment>: amount } },
 *     removedTaxes:    { <row>: [<payment>, ...] },
 *     transfers:       { <transfer>: { <purchase>: shares } },
 *     deliveries:      { <delivery>: { from: <delivery> } or { on: day, cost: amount, lumpSums: amount } },
 *     remarks:         { <row, account in a year, what is taxed there, its loss pots, all loss pots of a year,
 *                        event, payment or tranche>: text }
 *   }
 *
 * A row is a security in a securities account at the end of a year, "Row.id"
 * in lump_sum.py. An account in a year is a securities account, in Germany or
 * abroad, see potsId() below. An event is a sale, a dividend or interest, by the
 * uuid of its transaction. Everything else is the uuid of Portfolio Performance.
 * Of an exemption order, an account in a year has the whole amount, and a row or
 * an event what was used of it for that, if it is not what is calculated. The
 * same holds for the losses that cover a row or an event. The losses from
 * elsewhere of an account in a year have a line of their own, see externalId():
 * only a remark can be entered for it. One on loss pots has "pots/" before the account in a year, or before the year
 * if it is on those of all accounts; one on a tranche
 * "tranche/" before the transaction that brought its shares.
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
    const covered = under(entered, 'coveredLosses');
    const counted = under(entered, 'countedLumpSums');
    const byHand = under(entered, 'taxTransactions');
    const amounts = under(entered, 'taxAmounts');
    const removed = under(entered, 'removedTaxes');
    const transfers = under(entered, 'transfers');
    const deliveries = under(entered, 'deliveries');
    const remarks = under(entered, 'remarks');

    const rowsById = new Map(data.rows.map((row) => [row.id, row]));
    const eventIds = new Set(data.sales.concat(data.income).map((event) => event.id));
    /** A Vorabpauschale, a sale, a dividend or interest: what covers it can be entered, and a payment for it. */
    const isTaxed = (id) => rowsById.has(id) || eventIds.has(id);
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

    /** The name of a securities account in a year, and so of its loss pots: account_id() in figures.py. */
    function potsId(year, portfolio) {
        return year + '/' + portfolio;
    }

    /** The name of the losses from elsewhere of a securities account in a year, where they are taxed. */
    function externalId(year, portfolio) {
        return 'external/' + potsId(year, portfolio);
    }

    /**
     * The securities accounts in each of their years, by potsId().
     *
     * @param {number} to - the last year
     */
    function accountYears(to) {
        const accounts = new Set();
        Object.keys(data.firstYears).forEach(function (portfolio) {
            for (let year = Math.min(data.year, data.firstYears[portfolio]); year <= to; year++) {
                accounts.add(potsId(year, portfolio));
            }
        });
        return accounts;
    }

    /**
     * The name of everything that is taxed together, which is the Vorabpauschale, the sales and the income:
     * events_id() in figures.py.
     *
     * @param {(number|string)} name - of a year, or of a securities account in it: potsId()
     */
    function eventsId(name) {
        return 'events/' + name;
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

    /**
     * A rate that is entered, in percent; undefined for no entry.
     *
     * @param {string} name - "flatTax", or "surcharge" for the solidarity surcharge, which is a part of the flat tax
     */
    function taxPercent(name) {
        const percent = amountIn(entered, name);
        return isTaxPercent(percent) ? percent : undefined;
    }

    /** @param {number|null} percent - null: the usual one */
    function setTaxPercent(name, percent) {
        put(entered, name, percent);
    }

    /** The two a tax is calculated with, see taxOn() in cents.js: 0.25 for 25 %, and 0.055 for 5.5 % of that. */
    function taxRates() {
        const rateOf = function (name) {
            const percent = taxPercent(name);
            return percent === undefined ? data.taxRates[name] : percent / 100;
        };
        return { flat: rateOf('flatTax'), surcharge: rateOf('surcharge') };
    }

    /** Both in one, 0.26375 for 26.375 %: for what is estimated, and not taken by a bank to the cent. */
    function taxRate() {
        const rates = taxRates();
        return rates.flat * (1 + rates.surcharge);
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

    // ----------------------------------------------------------- losses

    /**
     * @param {string} name - of a row or an event
     * @returns {number|undefined} what the losses cover of it; undefined for no entry: what is calculated counts
     */
    function lossesOf(name) {
        const amount = amountIn(covered, name);
        return amount >= 0 ? amount : undefined;
    }

    /** @param {number|null} amount - null: nothing is entered */
    function setLosses(name, amount) {
        put(covered, name, amount);
    }

    // -------------------------------------------------- exemption order

    /**
     * @param {string} name - of a securities account in a year: the whole amount for it. Of a row or an event: how
     *        much of it was used for that
     * @returns {number|undefined} undefined for no entry: of a row or an event, what is calculated counts
     */
    function orderOf(name) {
        const amount = amountIn(orders, name);
        return amount >= 0 ? amount : undefined;
    }

    /** @param {number|null} amount - null: nothing is entered */
    function setOrder(name, amount) {
        put(orders, name, amount);
    }

    /**
     * Where the whole exemption order was entered before: beside the losses of a bank in a year, and for all banks
     * abroad in one place, the one of the tax return. The first of these accounts gets that one: they are added up.
     */
    function moveOrders() {
        const accounts = Object.keys(data.firstYears).filter(isAbroad);
        const move = function (id, amount) {
            if (orderOf(id) === undefined) {
                setOrder(id, amount);
            }
        };

        Object.keys(pots).filter((id) => amountIn(pots[id] || {}, 'order') !== undefined).forEach(function (id) {
            move(id, pots[id].order);
            setPot(id, 'order', null);
        });
        Object.keys(orders).forEach(function (name) {
            const [, year] = name.match(/^abroad\/(\d+)$/) || [];
            const first = accounts.find((account) => data.firstYears[account] <= Number(year));

            if (first) {
                move(potsId(year, first), orders[name]);
                delete orders[name];
            }
        });
    }
    moveOrders();

    /**
     * Where the losses of all banks abroad were entered before: in one place, the one of the tax return,
     * "abroad/<year>". The first of these accounts gets them, and the others start the year with none.
     */
    function moveLossesOfTaxReturn() {
        const accounts = Object.keys(data.firstYears).filter(isAbroad);

        for (let year = Math.min(...accounts.map((account) => data.firstYears[account])); year <= data.year; year++) {
            const id = 'abroad/' + year;
            const [first, ...others] = accounts.filter((account) => data.firstYears[account] <= year);

            ['company', 'other', 'external'].forEach(function (name) {
                const amount = amountIn(pots[id] || {}, name);
                if (amount === undefined) {
                    return;
                }
                setPot(potsId(year, first), name, amount);
                others.forEach((other) => setPot(potsId(year, other), name, name === 'external' ? null : 0));
            });
            delete pots[id];
        }
    }
    moveLossesOfTaxReturn();

    /**
     * A tax return had one remark for all banks abroad, "abroad/<year>" beside its Vorabpauschalen and "return/<year>"
     * beside its sales and income. The first of these banks that has any in this year gets it.
     */
    function moveRemarksOfTaxReturn() {
        Object.keys(remarks).forEach(function (name) {
            const [, kind, year] = name.match(/^(abroad|return)\/(\d+)$/) || [];
            const isOfRows = kind === 'abroad';
            const lines = isOfRows ? data.rows : data.sales.concat(data.income);
            const first = lines.find((line) => String(line.year) === year && isAbroad(line.portfolio));

            if (first) {
                const account = potsId(first.year, first.portfolio);
                const line = isOfRows ? account : eventsId(account);

                setRemark(line, [remarkOf(line), remarkOf(name)].filter((text) => text !== '').join('; '));
                delete remarks[name];
            }
        });
    }
    moveRemarksOfTaxReturn();

    // --------------------------------------------------------- payments

    /** The payments entered by hand, each with its rows and events: those that are in the file. */
    function rowsByPayment() {
        const found = {};

        Object.keys(byHand).filter(isTaxed).forEach(function (row) {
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
        // what a bank in Germany takes at the start of a year is for the one before
        const taken = inGermany.isInTime ? inGermany.rows.filter((row) => !isRowAbroad(row)) : [];
        if (taken.length > 0) {
            return Object.assign({}, inGermany, { rows: taken });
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
        // up to the next year: its loss pots show what is carried into it, see years_with_pots() in figures.py
        const accounts = accountYears(data.year + 1);
        // where something is taxed, also in a later year, by a transaction that is later than today. A
        // Vorabpauschale is taxed in the year of its virtual gain
        const taxed = data.sales.concat(data.income).map((event) => potsId(event.year, event.portfolio))
            .concat(data.rows.map((row) => potsId(row.receivedIn, row.portfolio)));
        // every year of an account has a line for all that is taxed in it
        const events = new Set(Array.from(accounts).concat(taxed).map(eventsId));
        const found = [];

        Object.keys(pots).filter((id) => !accounts.has(id)).forEach(function (id) {
            found.push({ entries: pots, name: id });
        });

        const booked = new Set(data.booked);
        // the loss pots of all accounts have a line in each of these years
        const years = new Set(Array.from(accounts, (account) => account.split('/')[0]));
        const isOf = (line, kind, names) => line.startsWith(kind) && names.has(line.slice(kind.length));
        const isLine = (line) => accounts.has(line) || events.has(line) || isTaxed(line) || payments.has(line)
            || isOf(line, 'pots/', accounts) || isOf(line, 'pots/', years) || isOf(line, 'external/', accounts)
            || isOf(line, 'tranche/', booked);
        Object.keys(remarks).filter((line) => !isLine(line))
            .forEach((line) => found.push({ entries: remarks, name: line }));

        // The order of an account has a line in each year until this one, and in a later one if something is taxed
        // in it, see _years_of() in exemption_tab.py
        const withOrder = new Set(Array.from(accountYears(data.year)).concat(taxed));
        Object.keys(orders).filter((name) => !withOrder.has(name) && !isTaxed(name))
            .forEach((name) => found.push({ entries: orders, name: name }));

        Object.keys(covered).filter((name) => !isTaxed(name))
            .forEach((name) => found.push({ entries: covered, name: name }));

        Object.keys(counted).filter((row) => !rowsById.has(row))
            .forEach((row) => found.push({ entries: counted, name: row }));

        [byHand, amounts, removed].forEach(function (entries) {
            Object.keys(entries).filter((row) => !isTaxed(row)).forEach(function (row) {
                found.push({ entries: entries, name: row });
            });
        });
        Object.keys(byHand).filter(isTaxed).forEach(function (row) {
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
        externalId: externalId,
        eventsId: eventsId,
        potsOf: potsOf,
        setPot: setPot,
        isTaxPercent: isTaxPercent,
        taxPercent: taxPercent,
        setTaxPercent: setTaxPercent,
        taxRates: taxRates,
        taxRate: taxRate,
        baseRateOf: baseRateOf,
        setBaseRate: setBaseRate,
        countedOf: countedOf,
        setCounted: setCounted,
        lossesOf: lossesOf,
        setLosses: setLosses,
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
