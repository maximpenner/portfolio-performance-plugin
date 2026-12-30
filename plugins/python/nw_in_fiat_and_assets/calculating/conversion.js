/*
 * Converts the net worth into units of an asset. The asset is chosen in the
 * page, so this runs there. Nothing here knows the page.
 */
window.nwInFiatAndAssetsConversion = (function () {
    'use strict';

    /**
     * How many units of the asset the net worth of each day would have bought on that day.
     *
     * @param {Array<number>} netWorth - one figure per day
     * @param {{start: number, prices: Array<number>}} asset - the prices of one unit, one per
     *        day, from the day "start" on, counted from 0
     * @returns {Array<number|null>} one figure per day; null where the asset has no price
     */
    function unitsOf(netWorth, asset) {
        return netWorth.map(function (amount, day) {
            const price = asset.prices[day - asset.start];
            return price === undefined ? null : amount / price;
        });
    }

    return { unitsOf: unitsOf };
})();
