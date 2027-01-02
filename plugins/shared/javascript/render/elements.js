/*
 * Shared by all JavaScript plugins: the graphical elements of
 * plugins/shared/web as functions that return nodes.
 *
 * Portfolio Performance loads every file of plugins/shared/javascript before
 * the scripts of a plugin. What a file offers is one global object; this one
 * is "ppRender".
 *
 * The functions have the names and the meaning of the ones of the Python
 * library (plugins/shared/python/render), written the way JavaScript writes
 * names. Strings become text, never markup. Where content is expected, a
 * node, a string or an array of both can be given.
 *
 * Portfolio Performance puts the files of <pp-timeline>, <pp-chart>,
 * <pp-sankey> and <pp-period> into the page only if the script of the plugin
 * mentions them: by the name of the tag, or by calling the functions below
 * (".timeline(", ".chart(", ".sankey(", ".periodFilter(").
 */
(function () {
    'use strict';

    /**
     * @param {string} tag name of the element, for example 'td'
     * @param {string} className classes of the element, '' for none
     * @param {Node|string|Array<Node|string>} [children] strings become
     *            text, never markup
     * @returns {HTMLElement}
     */
    function element(tag, className, children) {
        const node = document.createElement(tag);
        if (className)
            node.className = className;
        node.append(...[].concat(children === undefined || children === null ? [] : children));
        return node;
    }

    /**
     * An element that is filled from a JSON block inside it. In a page the
     * block is a <script>, which a script itself cannot make.
     */
    function withData(tag, data) {
        const block = element('template', '', JSON.stringify(data));
        block.setAttribute('type', 'application/json');
        return element(tag, '', block);
    }

    window.ppRender = {
        element: element,

        /** @param {number} [level] 1 to 3 */
        heading: function (text, level) {
            return element('h' + (level || 1), '', text);
        },

        /** @param {boolean} [muted] secondary text */
        paragraph: function (children, muted) {
            return element('p', muted ? 'pp-muted' : '', children);
        },

        /** @param {string} [kind] 'info', 'warning' or 'error' */
        notice: function (children, kind) {
            return element('div', 'pp-notice pp-notice-' + (kind || 'info'), children);
        },

        /** A small rounded label. */
        chip: function (text) {
            return element('span', 'pp-chip', text);
        },

        /** A box around content that belongs together. */
        panel: function (children) {
            return element('div', 'pp-panel', children);
        },

        /** What a click does is up to the plugin: add a listener to the node. */
        button: function (text) {
            const node = element('button', 'pp-button', text);
            node.type = 'button';
            return node;
        },

        /** A short text as a button; a click copies it to the clipboard. */
        copyText: function (children) {
            const node = element('button', 'pp-copy', children);
            node.type = 'button';
            node.title = 'Click to copy';
            return node;
        },

        /** Text shown as it is typed: in a font of equal width, with its line breaks. */
        code: function (text) {
            return element('pre', 'pp-code', text);
        },

        /** Content that is shown only after a click on its summary. */
        details: function (summary, children, opened) {
            const node = element('details', 'pp-details', [element('summary', '', summary)].concat(children));
            node.open = Boolean(opened);
            return node;
        },

        /**
         * A box with a line of its own at the top; a click on the line shows
         * or hides the content.
         *
         * @param {Node|string|Array<Node|string>} summary the line: a name,
         *            optionally followed by chips or muted text
         */
        section: function (summary, children, opened) {
            const node = element('details', 'pp-section', [
                element('summary', '', summary),
                element('div', 'pp-section-content', children)
            ]);
            node.open = Boolean(opened);
            return node;
        },

        /**
         * A button; a click on it shows the content in a window above the page.
         *
         * @param {string} label the text of the button
         * @param {string} heading the heading of the window
         * @param {string} [closeLabel] replaces the English text of the
         *            button that closes the window
         */
        dialog: function (label, heading, children, closeLabel) {
            const node = element('pp-dialog', '', children);
            node.setAttribute('label', label);
            node.setAttribute('heading', heading);
            if (closeLabel)
                node.setAttribute('close-label', closeLabel);
            return node;
        },

        /**
         * A row of boxes, each with a label and one prominent value.
         *
         * @param {Array<[string, string|number]>} values label and value of each box
         */
        tiles: function (values) {
            return element('div', 'pp-tiles', values.map((pair) => element('div', 'pp-tile', [
                element('div', 'pp-tile-label', String(pair[0])),
                element('div', 'pp-tile-value', String(pair[1]))
            ])));
        },

        /** @param {Array<[string, Node|string]>} pairs */
        keyValues: function (pairs) {
            const list = element('dl', 'pp-key-values');
            for (const pair of pairs)
                list.append(element('dt', '', pair[0]), element('dd', '', pair[1]));
            return list;
        },

        /**
         * @param {Array<{label: string, numeric?: boolean}>} columns numeric:
         *            right-aligned, with digits of equal width
         * @param {Array<Array<Node|string|number|{content: Node|string|number, sort: string|number}>>} rows
         *            a cell is its content, or an object with the content
         *            and what the cell is sorted by: a number, or a date in
         *            ISO format. An amount or a date as it is written for
         *            the reader does not sort by its text.
         * @param {Array<Node|string|number>} [footer] one more row, shown in
         *            bold, for totals
         * @param {boolean} [sortable] a click on a heading sorts the rows by
         *            that column
         */
        table: function (columns, rows, footer, sortable) {
            function cell(tag, column, value) {
                const sorted = value !== null && typeof value === 'object' && !(value instanceof Node);
                const content = sorted ? value.content : value;
                const node = element(tag, column.numeric ? 'pp-number' : '',
                    content instanceof Node ? content : String(content === undefined ? '' : content));

                if (sorted)
                    node.dataset.sort = String(value.sort === undefined || value.sort === null ? '' : value.sort);
                return node;
            }

            function rowOf(tag, values) {
                return element('tr', '', columns.map((column, index) => cell(tag, column, values[index])));
            }

            const parts = [
                element('thead', '', rowOf('th', columns.map((column) => column.label))),
                element('tbody', '', rows.map((row) => rowOf('td', row)))
            ];
            if (footer)
                parts.push(element('tfoot', '', rowOf('td', footer)));

            return element('table', sortable ? 'pp-table pp-sortable' : 'pp-table', parts);
        },

        /**
         * @param {Array<[string, Node|string|Array<Node|string>, string?]>} pages label
         *            and content of each tab; the first one is shown initially.
         *            A third entry is the name of its group: tabs that follow
         *            each other with the same one stand under it
         */
        tabs: function (pages) {
            return element('pp-tabs', '', pages.map((page) => {
                const tab = element('pp-tab', '', page[1]);
                tab.setAttribute('label', page[0]);
                if (page[2])
                    tab.setAttribute('group', page[2]);
                return tab;
            }));
        },

        /**
         * @param {{numeric?: boolean, invalid?: boolean, value?: string, placeholder?: string}} [options]
         *            numeric: right-aligned; invalid: marked as text that cannot be read
         */
        textInput: function (options) {
            const settings = options || {};
            const node = element('input', 'pp-input' + (settings.numeric ? ' pp-number' : '')
                + (settings.invalid ? ' pp-invalid' : ''));
            node.type = 'text';
            node.value = settings.value || '';
            if (settings.placeholder)
                node.placeholder = settings.placeholder;
            return node;
        },

        /**
         * A field for a text that can be long: it shows the first words, and
         * a button behind it opens a window with all of it. The plugin reads
         * and writes the <textarea> in it, and listens to that.
         *
         * @param {string} heading the heading of the window
         * @param {{value?: string, placeholder?: string, label?: string, closeLabel?: string}} [options]
         *            label and closeLabel: replace the English texts of the
         *            two buttons, the one that opens the window and the one
         *            that closes it
         */
        longTextInput: function (heading, options) {
            const settings = options || {};
            const field = element('textarea', 'pp-input');
            field.rows = 1;
            // inside the field, as in the HTML that a Python plugin writes: it is the value until something is typed
            field.textContent = settings.value || '';
            if (settings.placeholder)
                field.placeholder = settings.placeholder;

            const node = element('pp-long-text', '', field);
            node.setAttribute('heading', heading);
            if (settings.label)
                node.setAttribute('label', settings.label);
            if (settings.closeLabel)
                node.setAttribute('close-label', settings.closeLabel);
            return node;
        },

        /**
         * @param {Array<[string, string]>} options value and label of each entry
         * @param {string} [selected] value of the entry picked initially
         */
        select: function (options, selected) {
            const node = element('select', 'pp-select', options.map((pair) => {
                const option = element('option', '', pair[1]);
                option.value = pair[0];
                return option;
            }));
            if (selected !== undefined)
                node.value = selected;
            return node;
        },

        /**
         * A knob to drag from the one end of a range to the other. It shows
         * no figure: write the value next to it.
         *
         * @param {number} value
         * @param {number} [step] the values it can stand at are this far
         *            apart, counted from the minimum; 1 if not given
         */
        slider: function (value, minimum, maximum, step) {
            const node = element('input', 'pp-slider');
            node.type = 'range';
            node.min = minimum;
            node.max = maximum;
            node.step = step || 1;
            node.value = value;
            return node;
        },

        /**
         * Fields below each other, each with its name before it and a
         * remark behind it.
         *
         * @param {Array<[string, string, Element, string]>} rows for each
         *            field the id it gets, its name, the field itself and
         *            the remark, which can be empty
         */
        fields: function (rows) {
            const list = element('div', 'pp-fields');
            for (const row of rows) {
                const label = element('label', '', row[1]);
                label.htmlFor = row[0];
                // of a field for a long text, the field is inside
                (row[2].matches('pp-long-text') ? row[2].querySelector('textarea') : row[2]).id = row[0];
                list.append(label, row[2], element('span', 'pp-field-hint', row[3] || ''));
            }
            return list;
        },

        /**
         * The time filter: a box with the two ends of a period. Its
         * property "period" says what is entered; the fields send "input".
         * Its button goes back to the period it starts with, which should
         * therefore be the longest there is.
         *
         * @param {string} [from] the day it starts with, "2018-01-02"; empty: no limit
         * @param {string} [to] the same for the other end
         */
        periodFilter: function (from, to) {
            const node = element('pp-period', '');
            node.setAttribute('from', from || '');
            node.setAttribute('to', to || '');
            return node;
        },

        /**
         * Entries on a zoomable time axis.
         *
         * @param {object} data what <pp-timeline> reads: locale, groups,
         *            items, labels; see plugins/shared/web/README.md
         */
        timeline: function (data) {
            return withData('pp-timeline', data);
        },

        /**
         * A line, bar, pie or doughnut chart.
         *
         * @param {object} data what <pp-chart> reads: type, categories,
         *            series and more; see plugins/shared/web/README.md
         */
        chart: function (data) {
            return withData('pp-chart', data);
        },

        /**
         * A Sankey diagram: columns of blocks, and bands between them.
         *
         * @param {object} data what <pp-sankey> reads: columns, blocks,
         *            bands and more; see plugins/shared/web/README.md
         */
        sankey: function (data) {
            return withData('pp-sankey', data);
        }
    };
})();
