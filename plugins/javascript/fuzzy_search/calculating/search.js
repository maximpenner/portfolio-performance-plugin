/*
 * Which rows match what was typed: rows and text in, the rows that match out.
 * Nothing here knows the page.
 *
 * Every word must occur in a row, in any cell. Upper and lower case and accents
 * make no difference, and a word may be mistyped.
 *
 * The words are looked for by Fuse.js, a third-party library in
 * plugins/shared/web/vendor/fuse.js. Portfolio Performance puts it into the
 * page because this script calls it. Only a word with a digit is looked for
 * here: a number that is nearly the one typed is another number. So is the
 * reference of a transaction, "ppta-" and the signs after it.
 */
window.transactionSearch = (function () {
    'use strict';

    /**
     * The part of a word that may differ, as Fuse.js counts it: one sign in a
     * word of four to seven signs, two in one of eight to eleven and so on,
     * none in a shorter one. Two swapped signs count as two.
     */
    const THRESHOLD = 0.25;

    /** A word that is meant sign for sign: a number, or the reference of a transaction. */
    const isExact = (word) => /\d/.test(word) || isReference(word);
    const isReference = (word) => word.toLowerCase().startsWith(ppReferences.PREFIX);

    /** Lower case and without accents: "Société" becomes "societe". The text keeps its length. */
    function fold(text) {
        let folded = '';
        for (let index = 0; index < text.length; index++) {
            const sign = text[index].normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
            folded += sign.length === 1 ? sign : text[index];
        }
        return folded;
    }

    /**
     * What looks for the words in the rows.
     *
     * @param {Array<{cells: Array<{text: string, isCode?: boolean}>}>} rows
     * @returns {Fuse} every row as the list of the texts of its cells; the
     *          key of a cell is its number. A cell with a code is left out:
     *          a word does not mean the letters that happen to be in it.
     */
    function finderOf(rows) {
        const cells = rows.length ? rows[0].cells.filter((cell) => !cell.isCode).length : 0;

        return new Fuse(rows.map((row) => row.cells.map((cell) => cell.text)), {
            keys: Array.from({ length: cells }, (unused, index) => String(index)),
            // every word on its own, and all of them must occur in a row, in any cell
            useTokenSearch: true,
            tokenMatch: 'all',
            // a word is what stands between blanks: "12/05" and "c++" stay whole
            tokenize: /\S+/gu,
            threshold: THRESHOLD,
            ignoreDiacritics: true,
            includeMatches: true,
            // the rows are put in order here
            shouldSort: false
        });
    }

    /**
     * Where a number occurs in the cells of a row, sign for sign.
     *
     * @param {string} number folded
     * @param {Array<{folded: string, plain?: string, isCode?: boolean}>} cells
     *            plain: a figure without the marks between its thousands;
     *            isCode: only looked at for a reference, a number does not
     *            mean the digits that happen to be in it
     * @returns {Array<[number, number, number]>} cell, start and end of every place
     */
    function placesOfNumber(number, cells) {
        const places = [];

        cells.forEach((cell, index) => {
            if (cell.isCode && !isReference(number))
                return;

            const start = cell.folded.indexOf(number);
            if (start >= 0)
                places.push([index, start, start + number.length]);
            // "2946" finds "2,946.83"; all of the cell is the match then
            else if (cell.plain !== undefined && cell.plain.includes(number))
                places.push([index, 0, cell.folded.length]);
        });

        return places;
    }

    /**
     * The rows in which every word of what was typed occurs.
     *
     * @param {Fuse} finder from finderOf(rows)
     * @param {Array<{cells: object[]}>} rows
     * @param {string} query what was typed
     * @returns {Array<{row: object, near: number, places: Array<[number, number, number]>}>|null}
     *          near: how many words the row only has in another spelling.
     *          The rows with every word as typed come first, then those with
     *          more and more words that differ; otherwise in the order of the
     *          rows. null if nothing was typed.
     */
    function search(finder, rows, query) {
        const typed = query.split(/\s+/).filter(Boolean);
        if (!typed.length)
            return null;

        const numbers = typed.filter(isExact).map(fold);
        const words = typed.filter((word) => !isExact(word));

        // the words: Fuse.js; without one, every row is still in question
        const candidates = words.length
            ? finder.search(words.join(' ')).map((result) => ({
                row: rows[result.refIndex],
                order: result.refIndex,
                // Fuse.js names the last sign of a place, not the one after it
                places: [].concat(...result.matches.map((match) =>
                    match.indices.map((range) => [Number(match.key), range[0], range[1] + 1])))
            }))
            : rows.map((row, index) => ({ row: row, order: index, places: [] }));

        const found = [];
        for (const candidate of candidates) {
            const exact = numbers.map((number) => placesOfNumber(number, candidate.row.cells));
            if (exact.some((places) => !places.length))
                continue;

            candidate.places = candidate.places.concat(...exact);
            candidate.near = words.map(fold)
                .filter((word) => !candidate.row.cells.some((cell) => cell.folded.includes(word))).length;
            found.push(candidate);
        }

        return found.sort((a, b) => a.near - b.near || a.order - b.order);
    }

    return { fold, finderOf, search };
})();
