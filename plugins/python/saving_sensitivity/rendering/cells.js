/*
 * Connects the fields of the page with the calculation in savings.js: reads
 * what is entered, has the plan calculated and writes its figures into the
 * cells, the table and the charts, after every key. Nothing is calculated
 * here, and no figure is named here: the page says in its data which figure
 * goes where.
 *
 * Writing and reading figures and keeping what is entered is done by
 * pp-fields.js of plugins/shared/web.
 */
(function () {
    'use strict';

    const source = document.getElementById('saving-sensitivity-data');
    if (!source) {
        return;
    }

    const data = JSON.parse(source.textContent);
    const calculation = window.ppSavingSensitivity;

    function all(selector) {
        return Array.from(document.querySelectorAll(selector));
    }

    function notice(name, isShown) {
        all('[data-saving-notice="' + name + '"]').forEach(function (hint) {
            hint.hidden = !isShown;
        });
    }

    // figures in the language of Portfolio Performance, and fields that keep what is entered
    const fields = window.ppFields({
        format: data.format,
        missing: data.missing,
        // { savings: { saving: 400, timing: "advance", ... } }: what differs from the example
        key: 'savings',
        changed: function () {
            update();
        },
        kept: function (isKept) {
            notice('not-kept', !isKept);
        },
    });

    // --------------------------------------------------------------- page

    // what counts now for each field: of a figure also whether it can be read, of a list the entry picked
    const figures = {};
    const choices = {};

    all('input[data-saving-figure]').forEach(function (field) {
        const name = field.dataset.savingFigure;
        const limits = data.fields[name];

        figures[name] = fields.setting({
            field: field,
            // what stands in the field when the page is made
            standard: { value: fields.parse(field.value, true), text: field.value },
            isValid: function (value) {
                const isInside = value >= limits.lowest && value <= limits.highest;
                return isInside && (!limits.isWhole || Number.isInteger(value));
            },
            write: function (value) {
                return fields.plain(value, 0);
            },
            load: function () {
                return fields.entered[name];
            },
            store: function (value) {
                if (value === null) {
                    delete fields.entered[name];
                } else {
                    fields.entered[name] = value;
                }
            },
            changed: function () {
                update();
            },
        });
    });

    all('select[data-saving-choice]').forEach(function (field) {
        choices[field.dataset.savingChoice] = fields.choice(field, field.dataset.savingChoice);
    });

    const write = fields.cells('saving', data.cells);

    // the tables and the charts by name, each as what takes other figures
    const tables = {};
    all('[data-saving-table]').forEach(function (place) {
        tables[place.dataset.savingTable] = fields.rows(place.querySelector('table'));
    });

    const charts = {};
    all('[data-saving-chart]').forEach(function (place) {
        charts[place.dataset.savingChart] = fields.chart(place.querySelector('pp-chart'));
    });

    // -------------------------------------------------------------- update

    function update() {
        const entries = {};
        let isReadable = true;

        Object.keys(figures).forEach(function (name) {
            const entry = figures[name]();

            entries[name] = entry.value;
            isReadable = isReadable && !entry.isUnreadable && entry.value !== null;
        });
        Object.keys(choices).forEach(function (name) {
            entries[name] = choices[name]();
            isReadable = isReadable && entries[name] !== null;
        });

        const plan = isReadable ? calculation.planOf(entries) : null;

        write('figures', plan === null ? null : plan.figures, data.currency);
        // below a table, whose amounts have no currency
        write('sums', plan === null ? null : plan.sums);

        notice('no-result', plan === null);

        Object.keys(tables).forEach(function (name) {
            tables[name].clear();
            (plan === null ? [] : plan.tables[name]).forEach(function (row) {
                tables[name].add(
                    data.tables[name].map(function (column) {
                        const value = row[column.name];
                        return column.figure ? { value: value, figure: column.figure } : String(value);
                    })
                );
            });
        });

        Object.keys(charts).forEach(function (name) {
            const drawn = plan === null ? { categories: [], series: [] } : plan.charts[name];
            // along the axis a figure is written like every figure and a text is taken as it is; null leaves
            // what the page says there
            const categories = drawn.categories && drawn.categories.map(function (category) {
                return typeof category === 'number' ? fields.plain(category, 0) : category;
            });
            // where a chart varies an entry, a mark shows what is entered; null leaves the chart without one
            const marks = drawn.mark === undefined ? null : [{ series: 0, at: drawn.mark, text: data.mark }];
            charts[name](categories, drawn.series, null, marks);
        });
    }

    update();
})();
