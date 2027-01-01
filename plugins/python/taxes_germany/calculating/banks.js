/*
 * What each bank taxes, one event after the other, and what is left in its
 * loss pots: the Vorabpauschale of each fund, the dividends, distributions and
 * interest, the sales, and the losses from elsewhere that are entered for a
 * year. How the losses lower the tax says loss_pots.js, and what the exemption
 * order covers of the rest exemption.js. What both cover of one of them can be
 * entered.
 *
 * A bank is a securities account, in Germany or abroad: each has loss pots of
 * its own. An exemption order is one of a bank in Germany. The amounts of those
 * abroad are one together, because they are in one tax return.
 *
 * Only figures in, figures out: nothing here knows the page.
 */
window.ppTaxBanks = (function () {
    'use strict';

    const cents = window.ppTaxCents;

    /**
     * By day, and within a day in this order. "place" is the one in the data, "turn" the one in this order, and
     * "entered" what the losses cover of it if that is entered.
     */
    function eventsOf(data, entries, typeOf, rows, sold) {
        const lumpSums = rows.map((row, place) => ({
            kind: 'lumpSum',
            place: place,
            entered: entries.lossesOf(row.id),
            // the virtual gain is made in the year after the one of the base rate
            year: row.receivedIn,
            day: data.rows[place].day,
            portfolio: row.portfolio,
            isCompanyShare: false,
            taxable: row.taxable,
        })).filter((event) => event.taxable !== null);

        // also a dividend of a company is no gain on its shares
        const income = data.income.map((one, place) => ({
            kind: 'income',
            place: place,
            entered: entries.lossesOf(one.id),
            year: one.year,
            day: one.day,
            portfolio: one.portfolio,
            isCompanyShare: false,
            taxable: one.amount === null ? null : one.amount * typeOf(one.security).taxedPart,
        }));

        const sales = data.sales.map((sale, place) => ({
            kind: 'sale',
            place: place,
            entered: entries.lossesOf(sale.id),
            year: sale.year,
            day: sale.day,
            portfolio: sale.portfolio,
            isCompanyShare: typeOf(sale.security).isCompanyShare,
            taxable: sold[place],
        }));

        const events = lumpSums.concat(income, sales).sort(
            (one, other) => (one.day < other.day ? -1 : one.day > other.day ? 1 : 0)
        );

        events.forEach((event, turn) => { event.turn = turn; });
        return events;
    }

    /**
     * @param {object} data - what Python wrote into the page
     * @param {object} entries - of ppTaxEntries()
     * @param {function(string|null): {taxedPart: number, isCompanyShare: boolean}} typeOf - of a security, null for
     *        interest: the part of a gain that counts for the tax, and whether it is the share of a company
     * @param {Array<object>} rows - each Vorabpauschale with the results of countOf() in lump_sum.js
     * @param {Array<number|null>} sold - what counts of the gain of each sale, of taxableOf() in sales.js
     * @returns {Array<{portfolio: string, years: Array<object>}>} each securities account, and its years of yearsOf()
     *        in loss_pots.js. The running year is always one of them, and so is a later one in which something is
     *        taxed. Events of a year before the flat tax are in none. Each year also has its "id", see potsId() in
     *        entries.js; and for each pot the losses of the year, "companyNew" and "otherNew", without those from
     *        elsewhere, and what was used of all it had, "companyUsed" and "otherUsed". Each of the steps has the
     *        "tax" without an exemption order.
     *
     *        The exemption order: a step has what is "exempted" of it, below zero if a loss frees it again, and the
     *        tax that is "owed" on the rest. A year has what is "exempted" in it. Its "order" is the amount of the
     *        bank, and "orderLeft" what is not used of it: below zero if more is entered for the steps. Of a bank
     *        abroad both are those of all banks abroad together, and only one of them in a year "hasOrder", so that
     *        the amount is counted once; a bank in Germany always does. "ownOrder" is what is entered for the bank
     *        itself, also abroad. "orderForSale" is the amount saleOf() in sale.js counts with for one more sale at
     *        this bank
     */
    function banksOf(data, entries, typeOf, rows, sold) {
        const events = eventsOf(data, entries, typeOf, rows, sold);
        const rates = entries.taxRates();

        /** What a step is called where something is entered for it; undefined for the losses from elsewhere. */
        function nameOf(step) {
            const listed = { lumpSum: data.rows, income: data.income, sale: data.sales }[step.kind];
            return listed && listed[step.place].id;
        }

        const sumOf = (items, amountOf) => items.reduce((sum, item) => sum + amountOf(item), 0);

        /** The figures the page shows of the loss pots of a year. */
        function finish(year) {
            // those from elsewhere are entered, and no new ones
            const lossesOf = (isCompanyShare) => sumOf(
                year.steps.filter((step) => step.kind !== 'external' && step.isCompanyShare === isCompanyShare),
                (step) => Math.max(0, -(step.taxable || 0))
            );

            year.id = entries.potsId(year.year, year.portfolio);
            year.companyNew = lossesOf(true);
            year.otherNew = lossesOf(false);
            year.companyUsed = year.carried.company + year.companyNew - year.company;
            year.otherUsed = year.carried.other + year.external + year.otherNew - year.other;
        }

        /**
         * What the exemption order covers of each step, and what is left of it.
         *
         * @param {Array<object>} years - the same year of the banks that have one amount together: of one in
         *        Germany, or of all those abroad
         */
        function exempt(years) {
            years.forEach((year) => { year.ownOrder = entries.orderOf(year.id) || 0; });
            const order = sumOf(years, (year) => year.ownOrder);
            // of several banks in the order in which they are taxed; the losses from elsewhere count from the start
            const turnOf = (step) => (step.kind === 'external' ? -1 : step.turn);
            const steps = [].concat(...years.map((year) => year.steps)).sort(
                (one, other) => turnOf(one) - turnOf(other)
            );
            const used = steps.map((step) => entries.orderOf(nameOf(step)));
            const covered = window.ppTaxExemption.coveredOf(steps.map((step) => step.taxed), order, used);

            steps.forEach(function (step, place) {
                step.tax = cents.taxOn(step.taxed, rates);
                step.exempted = covered.exempted[place];
                step.owed = cents.taxOn(step.taxed - step.exempted, rates);
            });
            years.forEach(function (year, place) {
                year.exempted = sumOf(year.steps, (step) => step.exempted);
                year.order = order;
                year.orderLeft = order - covered.used;
                year.hasOrder = place === 0;
            });
            // what more of the amount would cover in a year: a step with an entry keeps what is entered for it
            const openOf = (year) => sumOf(
                year.steps.filter((step) => entries.orderOf(nameOf(step)) === undefined),
                (step) => step.taxed - step.exempted
            );
            years.forEach(function (year) {
                // what the losses leave of the year if nothing is entered for a step: one more sale is added to that
                const leftByLosses = window.ppTaxLossPots.setOff(year.carried, year.gains, year.isAbroad).taxed;
                // If a loss of the sale frees a part of the amount, it lowers this first: what is still taxed at
                // this bank, and at the others that have the amount with it what the freed part would cover
                const others = sumOf(years.filter((other) => other !== year), openOf);
                const stillTaxed = year.taxed - year.exempted + others;

                year.orderForSale = Math.max(0, leftByLosses - stillTaxed + Math.max(0, year.orderLeft));
            });
        }

        function bankOf(portfolio) {
            const own = events.filter((event) => event.portfolio === portfolio);
            const account = {
                portfolio: portfolio,
                from: Math.min(data.year, data.firstYears[portfolio]),
                enteredOf: (year) => entries.potsOf(entries.potsId(year, portfolio)),
            };
            // a Vorabpauschale has its line in the year of the virtual gain, also if the security is no fund
            const lines = rows.filter((row) => row.portfolio === portfolio).map((row) => row.receivedIn);
            // the next year is always one of them: its loss pots show what is carried into it
            const to = Math.max(data.year + 1, ...lines, ...own.map((event) => event.year));
            const years = window.ppTaxLossPots.yearsOf(account, to, own, entries.isAbroad(portfolio));

            years.forEach(finish);
            return { portfolio: portfolio, years: years };
        }

        const banks = Object.keys(data.firstYears).map(bankOf);
        const abroad = {};

        banks.forEach((bank) => bank.years.forEach(function (year) {
            if (year.isAbroad) {
                (abroad[year.year] || (abroad[year.year] = [])).push(year);
            } else {
                exempt([year]);
            }
        }));
        Object.keys(abroad).forEach((year) => exempt(abroad[year]));
        return banks;
    }

    /** Whether a figure of the page shows it: half a cent or more. None of the amounts here is below zero. */
    function isAmount(amount) {
        return amount >= cents.NOTHING;
    }

    /**
     * The exemption orders of all banks together.
     *
     * @param {Array<object>} banks - of banksOf()
     * @returns {Object<string, {order: number, exempted: number, orderLeft: number, accounts: Array<string>}>} by
     *        year: the amounts of the banks, what is used of them and what is not; and the securities "accounts" that
     *        are a part of these sums, in the order of the banks: an amount is entered for them, or they used one
     */
    function ordersOf(banks) {
        const totals = {};

        banks.forEach((bank) => bank.years.forEach(function (year) {
            const total = totals[year.year] || { order: 0, exempted: 0, orderLeft: 0, accounts: [] };

            total.exempted += year.exempted;
            // the banks abroad have one amount together
            if (year.hasOrder) {
                total.order += year.order;
                total.orderLeft += year.orderLeft;
            }
            if (isAmount(year.ownOrder) || isAmount(year.exempted)) {
                total.accounts.push(bank.portfolio);
            }
            totals[year.year] = total;
        }));
        return totals;
    }

    /**
     * The loss pots of all banks together.
     *
     * @param {Array<object>} banks - of banksOf()
     * @returns {Object<string, object>} by year: "companyStart" and "otherStart", the losses the banks start it with;
     *        the "external" losses; and for each pot, as banksOf() names them, the new losses, what was used, and what
     *        is left at the end. And the securities "accounts" that have one of these amounts, in the order of the
     *        banks
     */
    function potsOf(banks) {
        const totals = {};

        banks.forEach((bank) => bank.years.forEach(function (year) {
            const own = {
                companyStart: year.carried.company,
                companyNew: year.companyNew,
                companyUsed: year.companyUsed,
                company: year.company,
                otherStart: year.carried.other,
                external: year.external,
                otherNew: year.otherNew,
                otherUsed: year.otherUsed,
                other: year.other,
            };
            const total = totals[year.year] || { accounts: [] };

            Object.keys(own).forEach((name) => { total[name] = (total[name] || 0) + own[name]; });
            if (Object.keys(own).some((name) => isAmount(own[name]))) {
                total.accounts.push(bank.portfolio);
            }
            totals[year.year] = total;
        }));
        return totals;
    }

    return { banksOf: banksOf, ordersOf: ordersOf, potsOf: potsOf };
})();
