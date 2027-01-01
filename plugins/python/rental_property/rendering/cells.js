/*
 * Connects the fields of the page with the calculation in plan.js: reads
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

    const source = document.getElementById('rental-property-data');
    if (!source) {
        return;
    }

    const data = JSON.parse(source.textContent);
    const calculation = window.ppRentalProperty;

    function all(selector) {
        return Array.from(document.querySelectorAll(selector));
    }

    function notice(name, isShown) {
        all('[data-property-notice="' + name + '"]').forEach(function (hint) {
            hint.hidden = !isShown;
        });
    }

    // figures in the language of Portfolio Performance, and fields that keep what is entered
    const fields = window.ppFields({
        format: data.format,
        missing: data.missing,
        // { purchase: { land: 120000, rate: 3.8, payments: "yearly", ... } }: what differs from the example
        key: 'purchase',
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

    all('input[data-property-figure]').forEach(function (field) {
        const name = field.dataset.propertyFigure;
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
                return limits.isGrouped ? fields.plain(value, 0) : String(value);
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

    all('select[data-property-choice]').forEach(function (field) {
        choices[field.dataset.propertyChoice] = fields.choice(field, field.dataset.propertyChoice);
    });

    const write = fields.cells('property', data.cells);

    // the tables and the charts by name, each as what takes other figures
    const tables = {};
    all('[data-property-table]').forEach(function (place) {
        tables[place.dataset.propertyTable] = fields.rows(place.querySelector('table'));
    });

    const charts = {};
    all('[data-property-chart]').forEach(function (place) {
        charts[place.dataset.propertyChart] = fields.chart(place.querySelector('pp-chart'));
    });

    // the notices that the calculation decides on
    const named = all('[data-property-notice]')
        .map(function (hint) {
            return hint.dataset.propertyNotice;
        })
        .filter(function (name) {
            return name !== 'not-kept' && name !== 'no-result';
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
        named.forEach(function (name) {
            notice(name, plan !== null && plan.notices.indexOf(name) >= 0);
        });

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
            charts[name](categories, drawn.series);
        });
    }

    update();
})();
