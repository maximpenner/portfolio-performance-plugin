/*
 * The matches in the order of a column. Nothing here knows the page.
 */
window.transactionSorting = (function () {
    'use strict';

    /** Text in the order of the language, and "2" before "10". */
    const TEXT_ORDER = new Intl.Collator(undefined, { numeric: true, sensitivity: 'base' });

    /**
     * The matches in the order of one column. A cell is sorted by its
     * "sort": a number, or text. Rows with nothing in the column come last
     * in both directions; rows with the same value keep their order.
     *
     * @param {string} direction "ascending", "descending" or, for the order
     *            the matches have, "none"
     */
    function sorted(matches, column, direction) {
        if (direction === 'none')
            return matches;

        const sign = direction === 'descending' ? -1 : 1;

        return matches
            .map((match, place) => ({ match: match, place: place, value: match.row.cells[column].sort }))
            .sort((a, b) => {
                if (a.value === b.value)
                    return a.place - b.place;
                if (a.value === '' || b.value === '')
                    return a.value === '' ? 1 : -1;

                const order = typeof a.value === 'number' ? a.value - b.value : TEXT_ORDER.compare(a.value, b.value);
                return sign * order || a.place - b.place;
            })
            .map((entry) => entry.match);
    }

    return { sorted };
})();
