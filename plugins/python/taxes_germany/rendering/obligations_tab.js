/*
 * The tab "Vorabpauschale": the fields for another amount of a security in a
 * year, which then counts, and only the lines that say something. The figures are
 * written by figures.js. What the losses and the exemption order cover, and what
 * is owed and paid, is in the tab "Taxable Events".
 */
(function () {
    'use strict';

    const page = window.ppTaxPage;
    const fields = page.fields;
    const entries = page.entries;

    /** The elements with this attribute, by its value. */
    function byId(attribute) {
        return new Map(page.all('[' + attribute + ']').map((element) => [element.getAttribute(attribute), element]));
    }

    // ------------------------------------------------- another amount

    // The fields: empty as long as the calculated amount counts, which stands beside them. All three keep one entry,
    // the Vorabpauschale that counts. In the first it is entered as it is, in the others as what follows from it:
    // what is taxable of it, and the tax on that
    const cents = window.ppTaxCents;
    const securities = new Map(page.data.rows.map((row) => [row.id, row.security]));

    /** The part of a Vorabpauschale that is taxable, for the type its security has now; null if it is no fund. */
    function taxedPartOf(row) {
        const taxFree = page.data.types[entries.typeOf(securities.get(row))].taxFree;
        return taxFree === null ? null : 1 - taxFree;
    }

    // The fields of each kind, the places for what counts of all of them, and the figure that stands there.
    // isUsed: whether a Vorabpauschale follows from what is entered; shownOf: the amount of the field for a
    // Vorabpauschale; countedOf: the Vorabpauschale for the amount of the field
    const KINDS = [
        {
            fields: byId('data-tax-counted'),
            totals: byId('data-tax-counted-total'),
            figure: 'lumpSum',
            isUsed: () => true,
            shownOf: (row, counted) => counted,
            countedOf: (row, amount) => amount,
        },
        {
            fields: byId('data-tax-counted-taxable'),
            totals: byId('data-tax-counted-taxable-total'),
            figure: 'taxable',
            isUsed: (row) => taxedPartOf(row) > 0,
            shownOf: (row, counted) => counted * taxedPartOf(row),
            countedOf: (row, taxable) => taxable / taxedPartOf(row),
        },
        {
            fields: byId('data-tax-counted-tax'),
            totals: byId('data-tax-counted-tax-total'),
            figure: 'plainTax',
            // before losses and an exemption order; without a flat tax, no amount has a tax
            isUsed: (row) => taxedPartOf(row) > 0 && entries.taxRates().flat > 0,
            shownOf: (row, counted) => cents.taxOn(counted * taxedPartOf(row), entries.taxRates()),
            countedOf: (row, tax) => cents.taxedBy(tax, entries.taxRates()) / taxedPartOf(row),
        },
    ];

    /** What a field shows of the entry, in cents as the figures have it; undefined if there is nothing to show. */
    function amountOf(kind, row) {
        const counted = entries.countedOf(row);

        return typeof counted !== 'number' || !kind.isUsed(row) ? undefined : cents.round(kind.shownOf(row, counted));
    }

    /** Kept without rounding: so the field shows again what was typed into it. */
    function setAmount(kind, row, amount) {
        entries.setCounted(row, amount === null || !kind.isUsed(row) ? null : kind.countedOf(row, amount));
    }

    const written = (amount) => fields.format(amount, 2);

    /** A field shows what was entered in another one, unless it is the one in use or its text cannot be read. */
    function follow(field, amount) {
        if (document.activeElement !== field && !field.classList.contains('pp-invalid')) {
            field.value = typeof amount === 'number' ? written(amount) : '';
        }
    }

    KINDS.forEach((kind) => kind.fields.forEach(function (field, row) {
        fields.setting({
            field: field,
            standard: { value: null, text: '' },
            isValid: (amount) => amount >= 0,
            write: written,
            load: () => amountOf(kind, row),
            store: (amount) => setAmount(kind, row, amount),
            changed: page.refresh,
        });
        // once it is left, it shows what counts: a tax that no amount has became the next one below
        field.addEventListener('blur', () => follow(field, amountOf(kind, row)));
    }));

    /** The funds of a securities account in a year. */
    function fundsOf(account, results) {
        return results.rows.filter((row) => row.year + '/' + row.portfolio === account && row.isFund);
    }

    // ------------------------------------------------------ what is shown

    // the years, and the securities accounts in them
    const sections = byId('data-tax-section');
    const lines = byId('data-tax-line');
    const calculations = byId('data-tax-calculation');

    /** The ids of the securities that are worth a line, of their securities accounts and of their years. */
    function shownOf(rows) {
        const shown = new Set();

        // a security that is no fund has no Vorabpauschale
        rows.filter((row) => row.isFund || row.payments.length > 0).forEach(function (row) {
            [row.id, row.year + '/' + row.portfolio, String(row.year)].forEach((name) => shown.add(name));
        });
        return shown;
    }

    page.show(function (results) {
        const shown = shownOf(results.rows);

        sections.forEach((section, name) => { section.hidden = !shown.has(name); });
        lines.forEach((line, name) => { line.closest('tr').hidden = !shown.has(name); });

        // what counts of all of them, once an amount was entered for one
        KINDS.forEach(function (kind) {
            kind.totals.forEach(function (place, account) {
                const isEntered = fundsOf(account, results).some((row) => row.isEntered);
                const total = results.accounts[account][kind.figure];

                place.textContent = !isEntered ? '' : total === null ? page.data.missing : fields.format(total, 2);
            });
        });

        results.rows.forEach(function (row) {
            const place = calculations.get(row.id);

            KINDS.forEach(function (kind) {
                const field = kind.fields.get(row.id);

                // nothing can be entered for a security that is no fund, and nothing that leads to no amount
                field.classList.toggle('tax-unused', !row.isFund || !kind.isUsed(row.id));
                // each of the fields follows the others, the type of the security and the tax rate
                follow(field, amountOf(kind, row.id));
            });
            page.say(place, row.calculation === null ? '' : page.texts.status[row.calculation]);
            place.classList.toggle('tax-to-check', row.calculation === 'unknown');
        });
    });
})();
