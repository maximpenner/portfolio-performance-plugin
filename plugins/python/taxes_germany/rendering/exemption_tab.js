/*
 * The tab "Exemption Order": the amount that is entered for a securities account
 * in a year, none without an entry. The figures are written by figures.js, and
 * which account is abroad says loss_pots_tab.js.
 */
(function () {
    'use strict';

    const page = window.ppTaxPage;
    const fields = page.fields;
    const entries = page.entries;

    page.all('[data-tax-order]').forEach(function (field) {
        const id = field.dataset.taxOrder;

        fields.setting({
            field: field,
            standard: { value: null, text: '' },
            isValid: (amount) => amount >= 0,
            write: fields.plain,
            load: () => entries.orderOf(id),
            store: (amount) => entries.setOrder(id, amount),
            changed: page.refresh,
        });
    });
})();
