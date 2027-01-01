/*
 * For the tests: as much of a page as cells.js and pp-fields.js need. The
 * script of the page runs as soon as it is loaded and looks for its fields,
 * cells, charts and tables then, so it is handed over as a text.
 */
window.ppPropertyPage = (function () {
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
        const figures = made.figures.map((entry) => field('propertyFigure', entry[0], entry[1]));
        const choices = made.choices.map(function (entry) {
            const element = field('propertyChoice', entry[0], entry[1]);
            element.options = entry[2].map((value) => ({ value: value }));
            return element;
        });
        const cells = made.cells.map(function (entry) {
            const attributes = { 'data-property-row': entry[0], 'data-property': entry[1] };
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
            return { dataset: { propertyChart: entry[0] }, querySelector: () => chart, chart: chart };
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
            return { dataset: { propertyTable: entry[0] }, querySelector: () => table, rows: rows };
        });
        const notices = made.notices.map((name) => ({ dataset: { propertyNotice: name }, hidden: true }));

        found = {
            'input[data-property-figure]': figures,
            'select[data-property-choice]': choices,
            'span[data-property-row]': cells,
            '[data-property-chart]': charts,
            '[data-property-table]': tables,
            '[data-property-notice]': notices,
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
                const named = /^\[data-property-notice="(.*)"\]$/.exec(selector);
                if (named) {
                    return notices.filter((notice) => notice.dataset.propertyNotice === named[1]);
                }
                return found[selector] || [];
            },
        };
        (0, eval)(script);

        return shown();
    }

    function fieldOf(name) {
        return found['input[data-property-figure]']
            .concat(found['select[data-property-choice]'])
            .filter((element) => (element.dataset.propertyFigure || element.dataset.propertyChoice) === name)[0];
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
        found['span[data-property-row]'].forEach(function (cell) {
            const name = cell.getAttribute('data-property-row') + '.' + cell.getAttribute('data-property');
            texts[name] = cell.textContent;
            colors[name] = cell.classList.names.slice();
        });

        const values = {};
        const invalid = [];
        found['input[data-property-figure]'].concat(found['select[data-property-choice]']).forEach(function (element) {
            const name = element.dataset.propertyFigure || element.dataset.propertyChoice;
            values[name] = element.value;
            if (element.classList.names.indexOf('pp-invalid') >= 0) {
                invalid.push(name);
            }
        });

        const charts = {};
        found['[data-property-chart]'].forEach(function (place) {
            charts[place.dataset.propertyChart] = place.chart.drawn;
        });

        const tables = {};
        found['[data-property-table]'].forEach(function (place) {
            tables[place.dataset.propertyTable] = place.rows.map((row) =>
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
            notices: found['[data-property-notice]']
                .filter((notice) => !notice.hidden)
                .map((notice) => notice.dataset.propertyNotice),
            kept: kept,
            saves: saves,
        };
    }

    return { open: open, type: type, leave: leave, refuse: refuse, shown: shown };
})();
