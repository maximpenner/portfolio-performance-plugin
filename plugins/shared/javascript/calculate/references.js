/*
 * Shared by all JavaScript plugins: the code that stands for a transaction
 * and can be written into any text, for example into a note.
 *
 * Portfolio Performance loads every file of plugins/shared/javascript before
 * the scripts of a plugin. What a file offers is one global object; this one is
 * "ppReferences". plugins/shared/python/calculate/references.py makes the
 * same codes. See docs/references.md.
 */
(function () {
    'use strict';

    const PREFIX = 'ppta-';

    /** Signs of the uuid in a code; more only where two transactions have these in common. */
    const LENGTH = 8;

    const signsOf = (uuid) => uuid.toLowerCase().replace(/[^0-9a-z]/g, '');

    window.ppReferences = {
        PREFIX: PREFIX,

        /**
         * @param {Array<{uuid: string}>} transactions all of the file: a
         *            code is as long as it takes to tell them apart
         * @returns {string[]} the code of each transaction, in the same order
         */
        codesOf: function (transactions) {
            const byStart = new Map();
            const all = transactions.map((transaction) => signsOf(transaction.uuid));

            for (const signs of all) {
                const start = signs.slice(0, LENGTH);
                byStart.set(start, (byStart.get(start) || []).concat(signs));
            }

            return all.map((own) => {
                const others = byStart.get(own.slice(0, LENGTH)).filter((signs) => signs !== own);
                let length = LENGTH;
                while (length < own.length && others.some((other) => other.startsWith(own.slice(0, length))))
                    length += 1;
                return PREFIX + own.slice(0, length);
            });
        }
    };
})();
