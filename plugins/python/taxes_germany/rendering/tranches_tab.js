/*
 * The tab "Tranches": opens the window of a tranche. The figures are written by
 * figures.js.
 */
(function () {
    'use strict';

    window.ppTaxPage.data.positions.forEach(function (position, place) {
        position.lots.forEach(function (_, number) {
            document
                .querySelector('[data-tax-tranche="' + position.id + '/' + (number + 1) + '"]')
                .addEventListener('click', () => window.ppTaxWindows.tranche(place, number));
        });
    });
})();
