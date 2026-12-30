/*
 * For the tests: calls what cannot be called with figures alone, because it is
 * reached through an object or takes a function.
 */
window.ppTaxCalls = {
    /**
     * Functions of parsing/entries.js.
     *
     * @param {object} data - what Python writes into the page
     * @param {object} entered - what is kept for the file
     * @param {Array<Array>} calls - each the name of a function and its arguments, one after the other
     * @returns {{returned: Array, entered: object}} what each one returned, and what is kept afterwards
     */
    ofEntries: function (data, entered, calls) {
        const entries = window.ppTaxEntries(data, entered);
        const returned = calls.map((call) => entries[call[0]].apply(null, call.slice(1)));
        // what is undefined would be missing in the JSON
        return { returned: returned.map((value) => (value === undefined ? null : value)), entered: entered };
    },

    /**
     * yearsOf() of calculating/loss_pots.js.
     *
     * @param {Array<object>} accounts - as it takes them, but with what is "entered" by year, and not with a function
     */
    ofYears: function (accounts, to, events, isAbroad) {
        return window.ppTaxLossPots.yearsOf(accounts.map((account) => Object.assign({
            enteredOf: (year) => Object.assign({ external: 0 }, account.entered[year]),
        }, account)), to, events, isAbroad);
    },

    /**
     * The search of calculating/optimizer/solving.js, for the smallest of some figures.
     *
     * @param {Array<number>} figures
     * @param {number} doubt - what is known of a group: that nothing in it is smaller than its smallest less this
     * @returns {{cost: number, result: number, looks: number}} the smallest, its place, and the groups looked at
     */
    ofSearch: function (figures, doubt) {
        let looks = 0;

        function look(group) {
            const middle = Math.ceil((group.from + group.to) / 2);
            looks++;
            return {
                atLeast: Math.min(...figures.slice(group.from, group.to)) - doubt,
                cost: figures[group.from],
                result: group.from,
                parts: () => [{ from: group.from, to: middle }, { from: middle, to: group.to }]
                    .filter((part) => part.to - part.from < group.to - group.from),
            };
        }

        const found = window.ppTaxSolving.best({ from: 0, to: figures.length }, look, { cost: Infinity, result: null });
        return Object.assign({ looks: looks }, found);
    },
};
