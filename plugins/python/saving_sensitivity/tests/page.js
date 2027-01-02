/*
 * For the tests: as much of a page as cells.js and pp-fields.js need. The
 * script of the page runs as soon as it is loaded and looks for its fields,
 * cells, charts and tables then, so it is handed over as a text.
 */
window.ppSavingPage = (function () {
    'use strict';

    // what is found for each selector, what Portfolio Performance was asked to keep, and how often
    let found = {};
    let kept = null;
    let saves = 0;

    function classes() {
        const names = [];
        return {
            names: names,
            toggle: function (name, isOn) {
                const at = names.indexOf(name);
                if (isOn && at < 0) {
                    names.push(name);
                } else if (!isOn && at >= 0) {
                    names.splice(at, 1);
                }
            },
        };
    }

    function field(kind, name, value) {
        const listeners = {};
        const element = {
            dataset: {},
            value: value,
            classList: classes(),
            addEventListener: function (event, listener) {
                listeners[event] = listener;
            },
            fire: function (event) {
                listeners[event]();
            },
        };
        element.dataset[kind] = name;
        return element;
    }

    function cellOf(className) {
        return {
            className: className || '',
            textContent: '',
            classList: classes(),
            append: function (content) {
                this.textContent = String(content);
            },
        };
    }

    /**
     * Makes the page and runs its script.
     *
     * @param {string} script - cells.js
     * @param {object} data - what the page hands to it
     * @param {object} made - of made_of() in support.py
     * @param {object|null} state - what was kept the last time
     */
    function open(script, data, made, state) {
        const figures = made.figures.map((entry) => field('savingFigure', entry[0], entry[1]));
        const choices = made.choices.map(function (entry) {
            const element = field('savingChoice', entry[0], entry[1]);
            element.options = entry[2].map((value) => ({ value: value }));
            return element;
        });
        const cells = made.cells.map(function (entry) {
            const attributes = { 'data-saving-row': entry[0], 'data-saving': entry[1] };
            return Object.assign(cellOf(), { getAttribute: (name) => attributes[name] });
        });
        const charts = made.charts.map(function (entry) {
            const chart = {
                drawn: null,
                querySelector: () => ({ textContent: entry[1] }),
                update: function (drawn) {
                    chart.drawn = drawn;
                },
            };
            return { dataset: { savingChart: entry[0] }, querySelector: () => chart, chart: chart };
        });
        const tables = made.tables.map(function (entry) {
            const rows = [];
            const table = {
                tHead: { rows: [{ cells: entry[1].map((className) => ({ className: className })) }] },
                tBodies: [
                    {
                        replaceChildren: function () {
                            rows.length = 0;
                        },
                        insertRow: function () {
                            const row = [];
                            rows.push(row);
                            return {
                                insertCell: function () {
                                    const cell = cellOf();
                                    row.push(cell);
                                    return cell;
                                },
                            };
                        },
                    },
                ],
            };
            return { dataset: { savingTable: entry[0] }, querySelector: () => table, rows: rows };
        });
        const notices = made.notices.map((name) => ({ dataset: { savingNotice: name }, hidden: true }));

        found = {
            'input[data-saving-figure]': figures,
            'select[data-saving-choice]': choices,
            'span[data-saving-row]': cells,
            '[data-saving-chart]': charts,
            '[data-saving-table]': tables,
            '[data-saving-notice]': notices,
        };
        kept = null;
        saves = 0;

        window.ppState = state;
        window.ppSaveState = function (text) {
            kept = JSON.parse(text);
            saves += 1;
        };
        window.document = {
            getElementById: () => ({ textContent: JSON.stringify(data) }),
            querySelectorAll: function (selector) {
                const named = /^\[data-saving-notice="(.*)"\]$/.exec(selector);
                if (named) {
                    return notices.filter((notice) => notice.dataset.savingNotice === named[1]);
                }
                return found[selector] || [];
            },
        };
        (0, eval)(script);

        return shown();
    }

    function fieldOf(name) {
        return found['input[data-saving-figure]']
            .concat(found['select[data-saving-choice]'])
            .filter((element) => (element.dataset.savingFigure || element.dataset.savingChoice) === name)[0];
    }

    /** Types a text into a field, or picks an entry of a list, without leaving it. */
    function type(name, text) {
        fieldOf(name).value = text;
        fieldOf(name).fire('input');
        return shown();
    }

    /** Leaves a field. */
    function leave(name) {
        fieldOf(name).fire('change');
        return shown();
    }

    /** From now on Portfolio Performance does not keep what is entered, as with entries that are too long. */
    function refuse() {
        window.ppSaveState = function () {
            return false;
        };
        return shown();
    }

    /** What the page shows now. */
    function shown() {
        const texts = {};
        const colors = {};
        found['span[data-saving-row]'].forEach(function (cell) {
            const name = cell.getAttribute('data-saving-row') + '.' + cell.getAttribute('data-saving');
            texts[name] = cell.textContent;
            colors[name] = cell.classList.names.slice();
        });

        const values = {};
        const invalid = [];
        found['input[data-saving-figure]'].concat(found['select[data-saving-choice]']).forEach(function (element) {
            const name = element.dataset.savingFigure || element.dataset.savingChoice;
            values[name] = element.value;
            if (element.classList.names.indexOf('pp-invalid') >= 0) {
                invalid.push(name);
            }
        });

        const charts = {};
        found['[data-saving-chart]'].forEach(function (place) {
            charts[place.dataset.savingChart] = place.chart.drawn;
        });

        const tables = {};
        found['[data-saving-table]'].forEach(function (place) {
            tables[place.dataset.savingTable] = place.rows.map((row) =>
                row.map((cell) => ({ text: cell.textContent, classes: [cell.className].concat(cell.classList.names) }))
            );
        });

        return {
            texts: texts,
            colors: colors,
            values: values,
            invalid: invalid,
            charts: charts,
            tables: tables,
            notices: found['[data-saving-notice]']
                .filter((notice) => !notice.hidden)
                .map((notice) => notice.dataset.savingNotice),
            kept: kept,
            saves: saves,
        };
    }

    return { open: open, type: type, leave: leave, refuse: refuse, shown: shown };
})();
