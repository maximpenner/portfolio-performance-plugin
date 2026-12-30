/*
 * The tab "Loss Pots": the losses a bank starts a year with, those from
 * elsewhere, and only the banks and years that exist: a securities account abroad
 * has no pots of its own. The figures are written by figures.js.
 */
(function () {
    'use strict';

    const page = window.ppTaxPage;
    const fields = page.fields;
    const entries = page.entries;

    /** The field for one of the amounts of a year. */
    function setUp(id, line, name, standard) {
        const field = page.inside(line, name);

        fields.setting({
            field: field,
            standard: { value: standard, text: '' },
            isValid: (amount) => amount >= 0,
            write: fields.plain,
            load: () => entries.potsOf(id)[name],
            store: (amount) => entries.setPot(id, name, amount),
            changed: page.refresh,
        });
        return field;
    }

    const lines = page.all('button[data-tax-pots]').map(function (button) {
        const id = button.dataset.taxPots;
        const line = button.closest('tr');

        button.addEventListener('click', () => window.ppTaxWindows.pots(id));
        return {
            id: id,
            element: line,
            // without an entry a year starts with what the one before left
            company: setUp(id, line, 'company', null),
            other: setUp(id, line, 'other', null),
            external: setUp(id, line, 'external', 0),
        };
    });
    const banks = page.all('[data-tax-bank]');

    page.show(function (results) {
        const years = new Map([].concat(...results.banks.map((bank) => bank.years.map((year) => [year.id, year]))));

        lines.forEach(function (line) {
            const year = years.get(line.id);

            line.element.hidden = !year;
            if (year) {
                line.company.placeholder = fields.format(year.left.company, 2);
                line.other.placeholder = fields.format(year.left.other, 2);
            }
        });
        banks.forEach(function (bank) {
            bank.hidden = lines.every((line) => line.element.hidden || !bank.contains(line.element));
        });
    });
})();
