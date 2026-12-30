/*
 * What each bank taxes, one event after the other, and what is left in its
 * loss pots: the Vorabpauschale of each fund, the dividends, distributions and
 * interest, the sales, and the losses from elsewhere that are entered for a
 * year. How the losses lower the tax says loss_pots.js. An exemption order is
 * no part of it.
 *
 * A bank is a securities account in Germany. All those abroad are one, because
 * they are in one tax return. What each account has of a year is its share.
 *
 * Only figures in, figures out: nothing here knows the page.
 */
window.ppTaxBanks = (function () {
    'use strict';

    /** By day, and within a day in this order. "place" is the one in the data. */
    function eventsOf(data, typeOf, rows, sold) {
        const lumpSums = rows.map((row, place) => ({
            kind: 'lumpSum',
            place: place,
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
            year: one.year,
            day: one.day,
            portfolio: one.portfolio,
            isCompanyShare: false,
            taxable: one.amount === null ? null : one.amount * typeOf(one.security).taxedPart,
        }));

        const sales = data.sales.map((sale, place) => ({
            kind: 'sale',
            place: place,
            year: sale.year,
            day: sale.day,
            portfolio: sale.portfolio,
            isCompanyShare: typeOf(sale.security).isCompanyShare,
            taxable: sold[place],
        }));

        return lumpSums.concat(income, sales).sort(
            (one, other) => (one.day < other.day ? -1 : one.day > other.day ? 1 : 0)
        );
    }

    /**
     * @param {object} data - what Python wrote into the page
     * @param {object} entries - of ppTaxEntries()
     * @param {function(string|null): {taxedPart: number, isCompanyShare: boolean}} typeOf - of a security, null for
     *        interest: the part of a gain that counts for the tax, and whether it is the share of a company
     * @param {Array<object>} rows - each Vorabpauschale with the results of countOf() in lump_sum.js
     * @param {Array<number|null>} sold - what counts of the gain of each sale, of taxableOf() in sales.js
     * @returns {Array<{portfolio: (string|null), years: Array<object>}>} the securities account, null for all those
     *        abroad; and its years of yearsOf() in loss_pots.js. The running year is always one of them. Events of a
     *        year before the flat tax are in none. Each year, and each of its "shares", also has its "id", see
     *        potsId() in entries.js; its "companyGains" and "otherGains", without the losses from elsewhere; and the
     *        "tax" without an exemption order, as each of the steps
     */
    function banksOf(data, entries, typeOf, rows, sold) {
        const events = eventsOf(data, typeOf, rows, sold);
        const portfolios = Object.keys(data.firstYears);
        const taxRate = entries.taxRate();

        /** The figures the page shows of a year, or of the share of an account in it. */
        function finish(year, portfolio) {
            year.id = entries.potsId(year.year, portfolio);
            year.companyGains = year.gains.company;
            year.otherGains = year.gains.other + year.external;
            year.tax = year.taxed * taxRate;
        }

        function bankOf(portfolio, members) {
            const own = events.filter((event) => members.includes(event.portfolio));
            const accounts = members.map((member) => ({
                portfolio: member,
                from: Math.min(data.year, data.firstYears[member]),
                enteredOf: (year) => entries.potsOf(entries.potsId(year, member)),
            }));
            const to = Math.max(data.year, ...own.map((event) => event.year));
            const years = window.ppTaxLossPots.yearsOf(accounts, to, own, portfolio === null);

            years.forEach(function (year) {
                // the shares have the same steps
                year.steps.forEach((step) => { step.tax = step.taxed * taxRate; });
                finish(year, portfolio);
                year.shares.forEach((share) => finish(share, share.portfolio));
            });
            return { portfolio: portfolio, years: years };
        }

        const abroad = portfolios.filter((portfolio) => entries.isAbroad(portfolio));
        const banks = portfolios
            .filter((portfolio) => !entries.isAbroad(portfolio))
            .map((portfolio) => bankOf(portfolio, [portfolio]));
        return abroad.length === 0 ? banks : banks.concat(bankOf(null, abroad));
    }

    return { banksOf: banksOf };
})();
