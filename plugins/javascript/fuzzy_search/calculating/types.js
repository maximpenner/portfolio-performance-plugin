/*
 * The transactions of some types. Nothing here knows the page.
 */
window.transactionTypes = (function () {
    'use strict';

    /**
     * @param {Array<{type: string}>} rows
     * @param {string[]} known the types in the order they are wanted
     * @returns {string[]} the types that occur in the rows; one that is not
     *          known comes last
     */
    function typesOf(rows, known) {
        const used = [...new Set(rows.map((row) => row.type))];
        return [...known.filter((type) => used.includes(type)), ...used.filter((type) => !known.includes(type))];
    }

    /**
     * The matches of these types, in the order they have.
     *
     * @param {Array<{row: {type: string}}>} matches
     * @param {string[]} types
     */
    const among = (matches, types) => matches.filter((match) => types.includes(match.row.type));

    return { typesOf, among };
})();
