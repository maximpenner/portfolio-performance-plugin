/*
 * The tab "Vorabpauschale": what is entered for a security in a year, which is
 * what counts and what was used of an exemption order, and only the lines that
 * say something. The figures are written by figures.js, and when a tax is paid and
 * how it stands by tax_status.js.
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

    // -------------------------------------------------- what a sale deducts

    /** By the id of the row: lets the calculated amount count again. */
    const resets = new Map();
    const countedPlaces = byId('data-tax-counted');

    countedPlaces.forEach(function (place, row) {
        const field = page.inside(place, 'counted');
        // the calculated amount stands in the field from the start
        const standard = { value: fields.parse(field.value), text: field.value };

        const read = fields.setting({
            field: field,
            button: page.inside(place, 'reset'),
            standard: standard,
            isValid: (amount) => amount >= 0,
            write: fields.plain,
            load: () => entries.countedOf(row),
            store: (amount) => entries.setCounted(row, amount),
            changed: page.refresh,
        });
        read();

        page.inside(place, 'zero').addEventListener('click', () => page.type(field, '0'));

        resets.set(row, function () {
            field.value = standard.text;
            read();
            entries.setCounted(row, null);
        });
    });

    /** The funds of a securities account in a year. */
    function fundsOf(account, results) {
        return results.rows.filter((row) => row.year + '/' + row.portfolio === account && row.isFund);
    }

    const resetAll = byId('data-tax-reset-all');

    resetAll.forEach(function (button, account) {
        button.addEventListener('click', function () {
            fundsOf(account, page.results()).forEach((row) => resets.get(row.id)());
            page.changed();
        });
    });

    // ------------------------------------- what an exemption order covers

    const orders = byId('data-tax-order');

    orders.forEach((field, row) => fields.setting({
        field: field,
        standard: { value: 0, text: '' },
        isValid: (amount) => amount >= 0,
        write: fields.plain,
        load: () => entries.orderOf(row),
        store: (amount) => entries.setOrder(row, amount),
        changed: page.refresh,
    }));

    // ------------------------------------------------------ what is shown

    // the years, and the securities accounts in them
    const sections = byId('data-tax-section');
    const lines = byId('data-tax-line');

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

        // a button that would change nothing is not shown
        resetAll.forEach(function (button, account) {
            button.hidden = !fundsOf(account, results).some((row) => row.isEntered);
        });

        // nothing can be entered for a security that is no fund
        results.rows.forEach(function (row) {
            [countedPlaces, orders].forEach((places) => places.get(row.id).classList.toggle('tax-unused', !row.isFund));
        });
    });

    // ----------------------------------------------------------- to be done

    const attention = document.querySelector('[data-tax-notice="attention"]');

    // without a security that was held at the end of a year there is no such place
    if (attention) {
        page.show(function (results) {
            const count = results.findings.length;
            const texts = page.texts.attention;

            const text = count === 1 ? texts.one : texts.several;
            page.say(attention, count === 0 ? '' : page.fill(text, { count: count }));
        });
    }
})();
