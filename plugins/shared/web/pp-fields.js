/*
 * For a page whose figures follow what is entered in it: writes and reads
 * figures the way Portfolio Performance writes them in its language, makes
 * a field start with what was entered the last time, keeps what is entered
 * as the state of the plugin, writes new figures into cells and tables, and
 * hands them to a chart.
 *
 *   const fields = window.ppFields({
 *       format: { decimalSeparator: '.', groupingSeparator: ',' },
 *       key: 'conditions',
 *       changed: update,
 *       kept: function (isKept) { ... },
 *   });
 *
 *   const fees = fields.figure(input, 'fees', '9.00', function (value) { return value >= 0; });
 *   fees();                              // 9, or null if the field cannot be used
 *   fields.amount(1234.5, 'EUR');        // "1,234.50 EUR"
 *
 * - "format": the two separators of a figure
 * - "key": under which name the entries are in the state of the plugin, see
 *   "Keeping what is entered" in docs/api/plugin.md
 * - "file": in place of "key", if what is entered belongs to the file that is
 *   open in Portfolio Performance: its path. The entries of each file are kept
 *   apart, in "files" of the state
 * - "missing": what is written in place of a figure that does not exist
 * - "changed": called while something is typed, and again when it is done
 * - "kept": called when Portfolio Performance was asked to keep the entries,
 *   which is after every key: false if they are too long, or if the page is
 *   shown outside of it. If the file cannot be written, the status above the
 *   page says so, and nothing of it is known here
 *
 * Nothing is calculated here, and the file has no text of its own.
 */
window.ppFields = function (options) {
    'use strict';

    const separators = options.format;

    const MINUS = '\u2212';
    const PLUS = '+';
    const AMOUNT_DECIMALS = 2;
    // of a figure in a field
    const MOST_DECIMALS = 8;
    // of the last place that is written: 47.475 is a little less as a binary figure
    const ROUNDING = 1e-6;
    const DAY = /^\d{4}-\d{2}-\d{2}$/;

    // ------------------------------------------------------------ numbers

    /**
     * 1234.5 as "1,234.50"; a negative figure with a real minus sign, a positive one with "+" if asked for. Half of
     * the last place is rounded up, as in Python.
     */
    function format(value, decimals, withPlus) {
        const written = (Math.abs(value) + ROUNDING / Math.pow(10, decimals)).toFixed(decimals);
        const parts = written.split('.');
        const whole = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, separators.groupingSeparator);
        const text = parts.length > 1 ? whole + separators.decimalSeparator + parts[1] : whole;

        // what is written, not the figure, decides: -0.001 is "0.00", without a sign
        if (Number(written) === 0) {
            return text;
        }
        return (value < 0 ? MINUS : withPlus ? PLUS : '') + text;
    }

    /**
     * A figure with the decimals it has, and no zeros behind them.
     *
     * @param {number} [fewest] - decimals in any case; two if not given
     */
    function plain(value, fewest) {
        const fixed = value.toFixed(MOST_DECIMALS).replace(/0+$/, '');
        const least = fewest === undefined ? AMOUNT_DECIMALS : fewest;
        return format(value, Math.max(least, fixed.length - fixed.indexOf('.') - 1));
    }

    /**
     * The figure typed into a field: null if empty, NaN if it is no figure.
     *
     * @param {boolean} [withSign] - it can have a sign; without this one with a sign is no figure
     */
    function parse(text, withSign) {
        const typed = text
            .replace(/\s/g, '')
            .split(separators.groupingSeparator)
            .join('')
            .replace(separators.decimalSeparator, '.')
            .replace(MINUS, '-');

        if (typed === '') {
            return null;
        }
        return (withSign ? /^[+-]?\d+(\.\d+)?$/ : /^\d+(\.\d+)?$/).test(typed) ? Number(typed) : NaN;
    }

    /** A fraction as percent: 0.03 as "3.00 %". */
    function percent(rate, decimals) {
        return format(rate * 100, decimals) + ' %';
    }

    /** An amount of money, with its currency if there is one. */
    function amount(value, currency) {
        return format(value, AMOUNT_DECIMALS) + (currency ? ' ' + currency : '');
    }

    // ----------------------------------------------------- what is entered

    /** What is kept under a name; an empty object if there is nothing yet. */
    function under(parent, name) {
        const kept = parent[name];
        return kept && typeof kept === 'object' ? kept : (parent[name] = {});
    }

    // { <key>: { <name of a field>: what was entered, ... } } or { files: { <file>: { ... } } }
    const state = window.ppState && typeof window.ppState === 'object' ? window.ppState : {};
    const entered = options.file === undefined
        ? under(state, options.key)
        : under(under(state, 'files'), options.file);

    /** To be called by a script that has changed "entered" itself. */
    function keep() {
        // outside of Portfolio Performance there is no such function
        const canKeep = typeof window.ppSaveState === 'function';

        // false: the entries are too long to be kept
        options.kept(canKeep && window.ppSaveState(JSON.stringify(state)) !== false);
    }

    /**
     * A field that starts with what was entered the last time, or with its standard.
     *
     * @param {HTMLInputElement|HTMLSelectElement} input
     * @param {string} name - under which the entry is kept
     * @param {string} standard - what stands in the field without an entry
     * @param {function(string): *} read - what the text of the field means; null if it cannot be used
     * @param {function(*): string} write - the other way round
     * @returns {function(): *} what counts now; null if what stands in the field cannot be used
     */
    function field(input, name, standard, read, write) {
        function now() {
            const value = read(input.value);

            input.classList.toggle('pp-invalid', value === null);
            return value;
        }

        const kept = entered[name];
        input.value = kept !== undefined && read(write(kept)) !== null ? write(kept) : standard;

        function remember() {
            const value = now();

            if (value === null) {
                delete entered[name];
            } else {
                entered[name] = value;
            }
            keep();
            return value;
        }

        // while typing: calculate, and keep what stands there. A page can be left by a click
        // outside of it, and the field is then never told that the typing is done
        input.addEventListener('input', function () {
            remember();
            options.changed();
        });

        // when done: show how it was read
        input.addEventListener('change', function () {
            const value = remember();

            if (value !== null) {
                input.value = write(value);
            }
            options.changed();
        });

        return now;
    }

    /**
     * A field for a figure.
     *
     * @param {string} standard - as it stands in the field
     * @param {function(number): boolean} isValid - which figure may stand in the field
     */
    function figure(input, name, standard, isValid) {
        return field(
            input,
            name,
            standard,
            function (text) {
                const value = parse(text);
                return value !== null && isValid(value) ? value : null;
            },
            function (value) {
                return typeof value === 'number' && isFinite(value) ? plain(value) : '';
            }
        );
    }

    /** A field for a text. Any text counts, also none. */
    function text(input, name, standard) {
        return field(
            input,
            name,
            standard,
            function (typed) {
                return typed.trim();
            },
            function (value) {
                return typeof value === 'string' ? value : '';
            }
        );
    }

    /** A date field of the browser. Its value is always year-month-day. */
    function day(input, name, standard) {
        return field(
            input,
            name,
            standard,
            function (typed) {
                return DAY.test(typed) ? typed : null;
            },
            function (value) {
                return typeof value === 'string' ? value : '';
            }
        );
    }

    /** A list to pick from. What was picked the last time counts only if it is still in the list. */
    function choice(select, name) {
        const values = Array.from(select.options).map(function (option) {
            return option.value;
        });

        return field(
            select,
            name,
            select.value,
            function (value) {
                return values.includes(value) ? value : null;
            },
            function (value) {
                return value;
            }
        );
    }

    /**
     * A field with a default and, if there is one, a button that brings the default back. A field with
     * such a button is marked while it holds something else than the default. Its figure can have a sign.
     *
     * @param {HTMLInputElement} setup.field
     * @param {HTMLButtonElement} [setup.button]
     * @param {{value: (number|null), text: string}} setup.standard - what counts without an entry, and
     *        how it is written
     * @param {function(number): boolean} setup.isValid
     * @param {function(number): string} setup.write - an entry as it stands in the field
     * @param {function(): (number|undefined)} setup.load - what was entered the last time
     * @param {function(number|null)} setup.store - puts an entry into "entered"; null: takes it out
     * @param {function()} setup.changed - called after every change
     * @returns {function(): {value: (number|null), isEntered: boolean, isUnreadable: boolean}} what counts now
     */
    function setting(setup) {
        const input = setup.field;
        const button = setup.button;
        const standard = setup.standard;

        function read() {
            const typed = parse(input.value, true);
            const isUnreadable = typed !== null && !setup.isValid(typed);
            const isEntered = typed !== null && !isUnreadable && typed !== standard.value;

            input.classList.toggle('pp-invalid', isUnreadable);
            if (button) {
                input.classList.toggle('pp-entered', isEntered);
                button.disabled = input.value === standard.text;
            }

            return { value: isEntered ? typed : standard.value, isEntered: isEntered, isUnreadable: isUnreadable };
        }

        const kept = setup.load();
        const isKept = typeof kept === 'number' && setup.isValid(kept) && kept !== standard.value;
        input.value = isKept ? setup.write(kept) : standard.text;

        function remember() {
            const now = read();

            setup.store(now.isEntered ? now.value : null);
            keep();
            return now;
        }

        // while typing and when done, as for the other fields
        input.addEventListener('input', function () {
            remember();
            setup.changed();
        });
        input.addEventListener('change', function () {
            const now = remember();

            if (!now.isUnreadable) {
                input.value = now.isEntered ? setup.write(now.value) : standard.text;
            }
            setup.changed();
        });

        if (button) {
            button.addEventListener('click', function () {
                setup.store(null);
                input.value = standard.text;
                keep();
                setup.changed();
            });
        }

        return read;
    }

    // ----------------------------------------------------- cells and tables

    /**
     * Writes one figure into a cell.
     *
     * @param {Element} cell
     * @param {number|null|undefined} value - nothing: the sign for a missing figure is written
     * @param {{decimals: number, factor: (number|undefined), unit: (string|undefined), isAmount: (boolean|undefined),
     *        withPlus: (boolean|undefined), isColored: (boolean|undefined)}} figure - how it is written: times a
     *        factor, with the unit or, as an amount, with the currency behind it, with a sign also if it is above
     *        zero, and then green above zero and red below it
     * @param {string|null} [currency] - of an amount
     */
    function show(cell, value, figure, currency) {
        const shown = value === null || value === undefined
            ? null
            : format(value * (figure.factor || 1), figure.decimals, figure.withPlus);
        const unit = figure.isAmount ? currency : figure.unit;

        cell.textContent = shown === null ? options.missing : shown + (unit ? ' ' + unit : '');

        if (figure.isColored) {
            // by what is written: a gain of nothing has no color
            cell.classList.toggle('pp-positive', shown !== null && shown.charAt(0) === PLUS);
            cell.classList.toggle('pp-negative', shown !== null && shown.charAt(0) === MINUS);
        }
    }

    /**
     * The cells that stand in the page already, each as <span data-<name>-row="id" data-<name>="figure">.
     *
     * @param {string} name - for data-tax-row and data-tax: "tax"
     * @param {Object<string, object>} figures - by the name of a figure how it is written, see show()
     * @returns {function(string, (object|null), string=)} writes the figures of a row into its cells: the id
     *        of the row, an object with the figures by their names, and the currency of its amounts
     */
    function cells(name, figures) {
        const byRow = new Map();
        document.querySelectorAll('span[data-' + name + '-row]').forEach(function (cell) {
            const row = cell.getAttribute('data-' + name + '-row');
            byRow.set(row, (byRow.get(row) || []).concat(cell));
        });

        return function (row, values, currency) {
            (byRow.get(row) || []).forEach(function (cell) {
                const figure = cell.getAttribute('data-' + name);
                show(cell, values ? values[figure] : null, figures[figure], currency);
            });
        };
    }

    /**
     * A table whose rows are written by a script.
     *
     * @param {HTMLTableElement} table - with its headings; a cell is aligned like the heading of its column
     * @returns {{clear: function(), add: function(Array): HTMLTableRowElement}} a cell handed to add() is a
     *        text, an element, or a figure: its value, how it is written, and the currency of an amount
     */
    function rows(table) {
        const classes = Array.from(table.tHead.rows[0].cells).map(function (cell) {
            return cell.className;
        });

        return {
            clear: function () {
                table.tBodies[0].replaceChildren();
            },
            add: function (contents) {
                const row = table.tBodies[0].insertRow();

                contents.forEach(function (content, index) {
                    const cell = row.insertCell();
                    cell.className = classes[index];

                    if (content !== null && typeof content === 'object' && content.figure) {
                        show(cell, content.value, content.figure, content.currency);
                    } else {
                        cell.append(content);
                    }
                });
                return row;
            },
        };
    }

    // -------------------------------------------------------------- charts

    /**
     * @param {Element} element - a <pp-chart>, made with its texts and the names of its series
     * @returns {function(?Array<string>, Array<Array<number>>, string=, Array<object>=)} draws
     *        other figures: what stands along the axis, or null to leave it as the chart was
     *        made; the figures of each series in the order in which the chart names them; their
     *        unit if the chart was made without one; and its marks, if they are other ones
     */
    function chart(element) {
        const made = element && element.querySelector('[type="application/json"]');
        if (!made || typeof element.update !== 'function') {
            return function () {};
        }

        // read once: the element replaces the block with what it is handed
        const config = JSON.parse(made.textContent);

        return function (categories, values, unit, marks) {
            const drawn = Object.assign({}, config, { categories: categories || config.categories });
            if (unit) {
                drawn.unit = unit;
            }
            if (marks) {
                drawn.marks = marks;
            }
            drawn.series = config.series.map(function (series, index) {
                return Object.assign({}, series, { values: values[index] || [] });
            });

            element.update(drawn);
        };
    }

    return {
        entered: entered,
        keep: keep,
        format: format,
        plain: plain,
        parse: parse,
        percent: percent,
        amount: amount,
        figure: figure,
        text: text,
        day: day,
        choice: choice,
        setting: setting,
        show: show,
        cells: cells,
        rows: rows,
        chart: chart,
    };
};
