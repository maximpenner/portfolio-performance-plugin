/* For the tests: calls functions of the object ppFields() returns, which cannot be handed over. */
window.ppFieldsCalls = {
    /** What format() makes of each: a figure, its decimals and whether it has a plus sign. */
    format: function (separators, calls) {
        const fields = window.ppFields({ format: separators, key: 'test' });
        return calls.map((call) => fields.format.apply(null, call));
    },
};
