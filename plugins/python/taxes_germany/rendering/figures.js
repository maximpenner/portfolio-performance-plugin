/*
 * Writes the results, the type of each security and the tax rate into their
 * places, made by figure(), type_name(), tax_free_part() and tax_rate() in
 * figures.py. Texts, tables and fields are up to the script of their tab.
 */
(function () {
    'use strict';

    const page = window.ppTaxPage;
    const data = page.data;

    // The column or the text beside a figure has the currency. A gain is green, a loss is red
    const AMOUNT = { decimals: 2 };
    const GAIN = { decimals: 2, withPlus: true, isColored: true };
    const PERCENT = { decimals: 2, factor: 100, unit: '%', withPlus: true, isColored: true };

    const write = page.fields.cells('tax', {
        // of a Vorabpauschale, and most of it also of a sale
        lumpSum: AMOUNT,
        taxable: AMOUNT,
        losses: AMOUNT,
        exempted: AMOUNT,
        tax: AMOUNT,
        paid: AMOUNT,
        open: AMOUNT,
        // of shares
        cost: AMOUNT,
        value: AMOUNT,
        changePercent: PERCENT,
        deducted: AMOUNT,
        gain: GAIN,
        expected: AMOUNT,
        // of the loss pots of a year
        companyGains: GAIN,
        otherGains: GAIN,
        company: AMOUNT,
        other: AMOUNT,
        // of a payment
        left: AMOUNT,
    });

    function writeAll(totals) {
        Object.keys(totals).forEach((name) => write(name, totals[name]));
    }

    page.show(function (results) {
        results.rows.forEach((row) => write(row.id, row));
        writeAll(results.years);
        writeAll(results.accounts);
        writeAll(results.abroad);

        results.events.forEach((event) => write(event.id, event));
        writeAll(results.eventYears);
        writeAll(results.returns);

        data.positions.forEach(function (position, place) {
            write(position.id, results.positions[place].total);
            results.positions[place].lots.forEach((lot, index) => write(position.id + '/' + (index + 1), lot));
        });
        write('held', results.held);

        results.banks.forEach((bank) => bank.years.forEach(
            (year) => year.shares.forEach((share) => write('pots/' + share.id, share))
        ));

        data.payments.forEach(function (payment) {
            const assigned = results.payments[payment.id];
            // what was for none of what is listed was for other taxes
            write(payment.id, { left: assigned ? assigned.left : payment.amount });
        });
    });

    const typeNames = page.all('[data-tax-type-name]');
    const taxFreeParts = page.all('[data-tax-free]');
    const taxRates = page.all('[data-tax-rate]');

    function typeOf(security) {
        return data.types[page.entries.typeOf(security)];
    }

    page.show(function () {
        typeNames.forEach(function (place) {
            place.textContent = typeOf(place.dataset.taxTypeName).name;
        });
        taxFreeParts.forEach(function (place) {
            const taxFree = typeOf(place.dataset.taxFree).taxFree;
            place.textContent = taxFree === null ? data.missing : page.fields.percent(taxFree, 0);
        });
        taxRates.forEach(function (place) {
            place.textContent = page.fields.plain(page.entries.taxRate() * 100, 0) + ' %';
        });
    });
})();
