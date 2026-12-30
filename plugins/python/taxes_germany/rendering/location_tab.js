/*
 * The tab "Location": where the bank of each securities account is.
 */
(function () {
    'use strict';

    const page = window.ppTaxPage;
    const entries = page.entries;

    // what is picked in a list, see location_tab.py
    const IN_GERMANY = 'germany';
    const ABROAD = 'abroad';

    page.all('select[data-tax-location]').forEach(function (list) {
        const portfolio = list.dataset.taxLocation;

        list.value = entries.isAbroad(portfolio) ? ABROAD : IN_GERMANY;
        list.addEventListener('change', function () {
            entries.setAbroad(portfolio, list.value === ABROAD);
            page.changed();
        });
    });
})();
