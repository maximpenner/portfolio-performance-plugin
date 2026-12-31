/*
 * The page: the filters for the period and the types, the field for the words,
 * the sums, how many rows match, and the table. All of it follows what is
 * entered.
 */
window.transactionPage = (function () {
    'use strict';

    // from plugins/shared/javascript/render/elements.js
    const element = ppRender.element;

    /** More rows than this are only shown on request: a page with all of them reacts slowly. */
    const LIMIT = 300;

    /**
     * Milliseconds. If a search took longer than SLOW, the next one waits
     * until nothing was typed for PAUSE: with thousands of transactions a
     * search on every key would hold up the typing.
     */
    const SLOW = 50;
    const PAUSE = 200;

    /** One of the fields at the top. */
    function fieldOf(options) {
        const field = ppRender.textInput(options);
        field.classList.add('search-transactions-field');
        return field;
    }

    /** A box like the one of the time filter, with its name in the frame. */
    const filterBox = (name, content) => element('fieldset', 'pp-panel', [element('legend', '', name), content]);

    /**
     * A checkbox for each type, all checked at first, and two buttons that
     * check all of them or none.
     *
     * @param {string[]} types
     * @param {function()} changed called after every click
     * @returns {{node: Element, value: function(): string[]}} value: the types that are checked
     */
    function typeBoxes(types, changed) {
        const boxes = types.map((type) => {
            const box = element('input', '');
            box.type = 'checkbox';
            box.checked = true;
            box.addEventListener('change', changed);
            return box;
        });

        function buttonFor(text, isChecked) {
            const button = ppRender.button(text);
            button.addEventListener('click', () => {
                for (const box of boxes)
                    box.checked = isChecked;
                changed();
            });
            return button;
        }

        return {
            node: element('div', 'search-transactions-types', [
                element('div', 'search-transactions-boxes', types.map((type, index) =>
                    element('label', '', [boxes[index], transactionRows.TYPES[type] || type]))),
                buttonFor('All', true),
                buttonFor('None', false)
            ]),
            value: () => types.filter((type, index) => boxes[index].checked)
        };
    }

    /**
     * The fields with the sums, which can only be read.
     *
     * @param {string[]} currencies
     * @returns {Array<{column: number, currency: string, field: Element}>}
     */
    function sumFields(currencies) {
        const sums = [];
        transactionRows.COLUMNS.forEach((column, index) => {
            if (!column.isSummed)
                return;
            for (const currency of currencies) {
                const field = fieldOf({ numeric: true });
                field.classList.add('search-transactions-sum');
                field.readOnly = true;
                sums.push({ column: index, currency: currency, field: field });
            }
        });
        return sums;
    }

    /**
     * @param {{types: string[], currencies: string[]}} offered the types that
     *            get a checkbox, and the currencies that get a sum
     */
    function render(rows, offered, formats) {
        const all = transactionPeriod.spanOf(rows);
        const time = ppRender.periodFilter(all.from, all.to);
        const types = typeBoxes(offered.types, entered);
        const field = fieldOf({ placeholder: 'Search the transactions' });
        const sums = sumFields(offered.currencies);

        const status = ppRender.paragraph('', true);
        const finder = transactionSearch.finderOf(rows);
        const body = element('tbody', '');
        const more = ppRender.button('');
        // all rows of a search are shown after a click, until something else is entered
        let complete = false;
        // a search that took long waits until the typing pauses
        let slow = false;
        let waiting = 0;
        // set by a click on a heading, see "pp-sort" in plugins/shared/web/pp-elements.js
        let order = { column: 0, direction: 'none' };

        /** The end of the sentence that says how many rows match. */
        function nearly(near, found) {
            if (!near)
                return '.';
            if (near === found)
                return ', but only in another spelling.';
            return ', ' + formats.whole(near) + ' of them only in another spelling'
                + (order.direction === 'none' ? ': they are listed last.' : '.');
        }

        /** How many rows there are, and why. */
        function statusOf(found, isSearch) {
            const part = formats.whole(found.length) + ' of ' + formats.whole(rows.length) + ' transactions';

            if (time.period.isBackwards)
                return 'The period ends before it begins.';
            if (rows.length && !types.value().length)
                return 'No type is checked.';
            if (isSearch && !found.length)
                return 'No transaction matches.';
            if (isSearch)
                return part + ' match' + nearly(found.filter((match) => match.near > 0).length, found.length);

            const count = found.length === rows.length ? formats.whole(rows.length) + ' transactions'
                : part + ' pass the filters';
            return count + (order.direction === 'none' ? ', the newest first.' : '.');
        }

        function show() {
            const started = Date.now();
            const result = transactionSearch.search(finder, rows, field.value);
            const matches = result || rows.map((row) => ({ row: row, near: 0, places: [] }));
            const filtered = transactionTypes.among(transactionPeriod.within(matches, time.period), types.value());
            const found = transactionSorting.sorted(filtered, order.column, order.direction);
            const shown = complete ? found : found.slice(0, LIMIT);

            status.textContent = statusOf(found, Boolean(result));
            for (const sum of sums)
                sum.field.value = formats.amount(transactionSums.sumOf(found, sum.column, sum.currency), sum.currency);

            body.replaceChildren(...shown.map(transactionRows.node));

            more.hidden = shown.length === found.length;
            more.textContent = 'Show all ' + formats.whole(found.length) + ' (the first '
                + formats.whole(LIMIT) + ' are shown)';

            slow = Date.now() - started > SLOW;
        }

        /** Shows what is found now; called whenever something was typed or checked. */
        function entered() {
            complete = false;
            clearTimeout(waiting);
            waiting = setTimeout(show, slow ? PAUSE : 0);
        }

        for (const input of [time, field])
            input.addEventListener('input', entered);
        more.addEventListener('click', () => {
            complete = true;
            show();
        });

        const head = element('tr', '', transactionRows.COLUMNS.map((column) =>
            element('th', column.numeric ? 'pp-number' : '', column.label)));

        // only a part of the rows is in the page, so the order is made here and not by the table
        const table = element('table', 'pp-table pp-sortable', [element('thead', '', head), body]);
        table.addEventListener('pp-sort', (event) => {
            event.preventDefault();
            order = event.detail;
            show();
        });

        document.body.append(
            time,
            filterBox('Type Filter', types.node),
            ppRender.fields([
                ['search-transactions-words', 'Search', field, ''],
                ...sums.map((sum, index) => ['search-transactions-sum-' + index,
                    'Sum of ' + transactionRows.COLUMNS[sum.column].label, sum.field,
                    index ? '' : 'The total of all transactions found, including those not listed. Incoming and '
                        + 'outgoing money is added up alike.'])
            ]),
            ppRender.paragraph('Every word you type must occur in the transaction, in any column. Words of four '
                + 'letters or more may be mistyped. Shorter words and numbers must be exact.', true),
            ppRender.paragraph('Click a column heading to sort by that column. The third click restores the original '
                + 'order.', true),
            ppRender.paragraph('Every transaction has a reference. To link two transactions, click the reference of '
                + 'one to copy it, and paste it into the note of the other. A search for the reference then finds '
                + 'both.', true),
            status,
            table,
            more
        );

        show();
        field.focus();
    }

    return { render };
})();
