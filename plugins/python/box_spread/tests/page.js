/*
 * For the tests: as much of a page as loan_cells.js needs. It runs as soon as
 * it is loaded and looks for its cells then, so it is handed over as a text.
 */
window.ppBoxSpreadPage = (function () {
    'use strict';

    // the kind of a field, as it is written in the page -> as a script reads it
    const KINDS = { figure: 'loanFigure', text: 'loanText', day: 'loanDay' };

    /**
     * @param {string} script - loan_cells.js
     * @param {object} data - what the page hands to it
     * @param {Array<[string, string]>} fields - kind and name of each field
     * @param {Array<[string, string]>} cells - row and figure of each cell
     * @returns {Array<string>} what the script wrote into each cell
     */
    function textsOf(script, data, fields, cells) {
        const found = {
            'span[data-loan-row]': cells.map((cell) => ({ dataset: { loanRow: cell[0], loan: cell[1] } })),
        };
        Object.keys(KINDS).forEach(function (kind) {
            found['input[data-loan-' + kind + ']'] = fields.filter((field) => field[0] === kind).map((field) => ({
                dataset: { [KINDS[kind]]: field[1] },
                classList: { toggle: function () {} },
                addEventListener: function () {},
            }));
        });

        window.document = {
            getElementById: () => ({ textContent: JSON.stringify(data) }),
            querySelector: () => null,
            querySelectorAll: (selector) => found[selector] || [],
        };
        (0, eval)(script);

        return found['span[data-loan-row]'].map((cell) => cell.textContent);
    }

    return { textsOf: textsOf };
})();
