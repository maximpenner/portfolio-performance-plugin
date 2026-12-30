/*
 * Draws the net worth in units of the asset that is chosen in the list, with
 * axes that start at zero if the checkbox is checked, and has both kept. The
 * conversion is done by conversion.js.
 */
(function () {
    'use strict';

    const data = JSON.parse(document.getElementById('nw-in-fiat-and-assets-data').textContent);
    const list = document.getElementById('nw-in-fiat-and-assets-choice');
    const zero = document.getElementById('nw-in-fiat-and-assets-zero');
    const remark = document.querySelector('[data-asset="prices"]');
    const chart = document.querySelector('pp-chart');

    // read once: the chart replaces it with what it is handed
    const made = JSON.parse(chart.querySelector('[type="application/json"]').textContent);

    const FEWEST_DECIMALS = 2;
    const MOST_DECIMALS = 8;
    // of the largest figure
    const DIGITS = 5;

    const fields = window.ppFields({
        format: data.format,
        // { <file>: { asset: <uuid of the security>, startAtZero: true } }
        key: data.file,
        changed: show,
        kept: function (isKept) {
            document.querySelector('[data-asset="not-kept"]').hidden = isKept;
        },
    });
    const chosen = fields.choice(list, 'asset');

    zero.checked = fields.entered.startAtZero === true;
    zero.addEventListener('change', function () {
        fields.entered.startAtZero = zero.checked;
        fields.keep();
        show();
    });

    /** 0.01234567 bitcoin and 1234.56 shares: as many decimals as the size of the figures needs. */
    function decimalsFor(units) {
        const largest = units.reduce(function (most, value) {
            return Math.max(most, Math.abs(value || 0));
        }, 0);
        const whole = largest > 0 ? Math.floor(Math.log10(largest)) + 1 : 1;

        return Math.min(MOST_DECIMALS, Math.max(FEWEST_DECIMALS, DIGITS - whole));
    }

    let shown = null;

    function show() {
        const uuid = chosen();
        const wanted = uuid + (zero.checked ? ' from zero' : '');
        // the browser reports each choice twice
        if (uuid === null || wanted === shown) {
            return;
        }
        shown = wanted;

        const asset = data.assets[uuid];
        const inCurrency = made.series[0];
        const units = window.nwInFiatAndAssetsConversion.unitsOf(inCurrency.values, asset);

        remark.textContent = asset.remark;
        chart.update(Object.assign({}, made, {
            series: [inCurrency, Object.assign({}, made.series[1], { label: asset.series, values: units })],
            rightAxis: Object.assign({}, made.rightAxis, { decimals: decimalsFor(units) }),
            startAtZero: zero.checked,
        }));
    }

    show();
})();
