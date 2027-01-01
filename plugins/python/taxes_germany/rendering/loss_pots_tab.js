/*
 * The tab "Loss Pots": the losses a securities account starts a year with, those
 * from elsewhere, and which account is abroad. The figures are written by
 * figures.js.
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

    const lines = new Map(page.all('button[data-tax-pots]').map(function (button) {
        const id = button.dataset.taxPots;
        const line = button.closest('tr');

        button.addEventListener('click', () => window.ppTaxWindows.pots(id));
        return [id, {
            // without an entry a year starts with what the one before left
            company: setUp(id, line, 'company', null),
            other: setUp(id, line, 'other', null),
            external: setUp(id, line, 'external', 0),
        }];
    }));
    const abroad = page.all('[data-tax-abroad]');

    page.show(function (results) {
        results.banks.forEach((bank) => bank.years.forEach(function (year) {
            const line = lines.get(year.id);
            // a year after the next one can have gains at a bank, by a transaction of the future: it has no line here
            if (line) {
                line.company.placeholder = fields.format(year.left.company, 2);
                line.other.placeholder = fields.format(year.left.other, 2);
            }
        }));
        abroad.forEach((place) => { place.hidden = !entries.isAbroad(place.dataset.taxAbroad); });
    });
})();
