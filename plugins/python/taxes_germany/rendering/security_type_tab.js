/*
 * The tab "Security Type": what each security is. figures.js writes it wherever
 * else the security is shown.
 */
(function () {
    'use strict';

    const page = window.ppTaxPage;
    const entries = page.entries;

    page.all('select[data-tax-type]').forEach(function (list) {
        const security = list.dataset.taxType;

        list.value = entries.typeOf(security);
        list.addEventListener('change', function () {
            entries.setType(security, list.value);
            page.changed();
        });
    });
})();
