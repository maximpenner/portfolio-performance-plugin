/*
 * The sum of a column, one for each currency: amounts in different currencies
 * cannot be added. Nothing here knows the page.
 */
window.transactionSums = (function () {
    'use strict';

    /** An amount has two decimals. Whole numbers are added without an error in the last one. */
    const PARTS = 100;

    /** @returns {string[]} the currencies of the rows in alphabetical order, the one of the file first */
    function currenciesOf(rows, baseCurrency) {
        const isOther = (currency) => (currency === baseCurrency ? 0 : 1);
        return [...new Set(rows.map((row) => row.currency))]
            .sort((a, b) => isOther(a) - isOther(b) || a.localeCompare(b));
    }

    /**
     * @param {Array<{row: {currency: string, cells: Array<{sort: number}>}}>} matches
     * @param {number} column one with a figure in every row
     * @param {string} currency the rows in other currencies are left out
     */
    function sumOf(matches, column, currency) {
        return matches
            .filter((match) => match.row.currency === currency)
            .reduce((sum, match) => sum + Math.round(match.row.cells[column].sort * PARTS), 0) / PARTS;
    }

    return { currenciesOf, sumOf };
})();
