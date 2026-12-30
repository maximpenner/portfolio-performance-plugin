/*
 * The tab "Tax Rate": the one every tab calculates with, and the base rates that
 * are not in rules.py yet. Python calculates with a base rate: it counts when the
 * plugin is run again.
 */
(function () {
    'use strict';

    const page = window.ppTaxPage;
    const fields = page.fields;
    const entries = page.entries;
    const field = page.part('tax-rate');

    // without transactions the tab has no fields
    if (!field) {
        return;
    }

    /** In percent, with the decimals it has and no zeros behind them. */
    function short(percent) {
        return fields.plain(percent, 0);
    }

    // ------------------------------------------------------------ tax rate

    const taxRate = fields.setting({
        field: field,
        // it stands in the field from the start
        standard: { value: fields.parse(field.value), text: field.value },
        isValid: entries.isTaxPercent,
        write: short,
        load: entries.taxPercent,
        store: entries.setTaxPercent,
        changed: page.refresh,
    });

    // each enters one rate
    const buttons = page.all('button[data-tax-percent]');

    buttons.forEach(function (button) {
        button.addEventListener('click', () => page.type(field, short(Number(button.dataset.taxPercent))));
    });

    page.show(function () {
        const percent = taxRate().value;

        buttons.forEach(function (button) {
            button.setAttribute('aria-pressed', String(Number(button.dataset.taxPercent) === percent));
        });
    });

    // ----------------------------------------------------------- base rates

    page.all('input[data-tax-base-rate]').forEach(function (field) {
        const year = field.dataset.taxBaseRate;

        fields.setting({
            field: field,
            standard: { value: null, text: '' },
            // it can be below zero, as in 2021
            isValid: (percent) => Math.abs(percent) < 100,
            write: short,
            load: () => entries.baseRateOf(year),
            store: (percent) => entries.setBaseRate(year, percent),
            changed: page.openAgain,
        });
    });
})();
