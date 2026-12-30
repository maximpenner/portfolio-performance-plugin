/*
 * Shared by all JavaScript plugins: the input with its references followed.
 *
 * Portfolio Performance loads every file of plugins/shared/javascript before
 * the scripts of a plugin. What a file offers is one global object; this one
 * is "ppParse".
 */
(function () {
    'use strict';

    /** Fields of a transaction that hold the uuid of another object. */
    const REFERENCES = ['security', 'account', 'portfolio', 'targetAccount', 'targetPortfolio'];

    /** The sections of the input that are read here. */
    const SECTIONS = ['securities', 'accounts', 'portfolios', 'transactions'];

    window.ppParse = {
        /**
         * The transactions of the input, each with the objects it refers to
         * in place of their uuid: "security" is the entry of
         * input.securities, "account" and "targetAccount" are entries of
         * input.accounts, "portfolio" and "targetPortfolio" of
         * input.portfolios. The input itself is not changed.
         *
         * A plugin that asks for certain sections only (see "required_data" in
         * its plugin.json) must ask for the ones it wants to follow: a
         * reference into a section that is missing becomes undefined.
         *
         * @param {object} input the document, "ppInput"
         * @returns {object[]} oldest first
         * @throws {Error} if Portfolio Performance could not build one of the
         *         sections: the page would show too little and nobody would
         *         notice
         */
        transactions: function (input) {
            const failed = (input.errors || []).filter((error) => SECTIONS.includes(error.section));
            if (failed.length)
                throw new Error('Portfolio Performance could not build a part of the input: '
                    + failed.map((error) => error.section + ' (' + error.message + ')').join(', ')
                    + '. This can happen while something is changed in the file: open the plugin again.');

            const byUuid = new Map();
            for (const list of [input.securities, input.accounts, input.portfolios])
                for (const item of list || [])
                    byUuid.set(item.uuid, item);

            return (input.transactions || []).map((transaction) => {
                const resolved = Object.assign({}, transaction);
                for (const key of REFERENCES)
                    if (key in transaction)
                        resolved[key] = byUuid.get(transaction[key]);
                return resolved;
            });
        }
    };
})();
