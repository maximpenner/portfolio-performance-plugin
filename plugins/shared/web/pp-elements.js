/*
 * Behaviour of the elements in pp-elements.css that need script.
 *
 * <pp-tabs>
 *   <pp-tab label="First">...</pp-tab>
 *   <pp-tab label="Second" selected>...</pp-tab>
 * </pp-tabs>
 *
 * Tabs that follow each other with the same group="..." stand under its name.
 *
 * <pp-dialog label="Details" heading="Details of the entry">...</pp-dialog>
 *
 * <pp-long-text heading="Remark"><textarea class="pp-input" rows="1"></textarea></pp-long-text>
 *
 * <table class="pp-table pp-sortable">...</table>
 *
 * <button type="button" class="pp-copy">text to copy</button>
 *
 * It also puts the page back the way it was left, see "view" below, and tells
 * scripts the colors of the palette, see ppColor().
 *
 * Include this file at the end of <body>, after the elements.
 */
(function () {
    'use strict';

    /**
     * Fired on a <pp-tab> each time it becomes visible, and on the window of
     * a <pp-dialog> each time it is shown. Elements that measure themselves,
     * like <pp-timeline>, listen to it on the document.
     */
    const TAB_SHOWN = 'pp-tab-shown';

    // ------------------------------------------------------------- colors

    /** The names of the palette in pp-elements.css. */
    const COLOR_NAMES = ['blue', 'orange', 'purple', 'green', 'pink', 'yellow', 'teal', 'red', 'gray'];

    /**
     * A color as a plugin gives it, for a style sheet.
     *
     * @param {string} [color] a name of the palette, or "#rrggbb"
     * @returns {string|null} null if it is neither
     */
    window.ppColor = function (color) {
        if (COLOR_NAMES.includes(color)) {
            return 'var(--ppe-' + color + ')';
        }
        return /^#[0-9a-fA-F]{6}$/.test(color || '') ? color : null;
    };

    // --------------------------------------------------------------- view
    //
    // How the page looked when it was left: the tab that was shown, the
    // sections that were open, how a table was sorted. Portfolio Performance
    // keeps it while the file stays open and hands it to the next page of
    // the plugin as "window.ppView"; the page reports every change with
    // "ppSaveView". It is kept in memory only. Without Portfolio Performance
    // both are missing, and a page starts the way it is written.

    /**
     * The elements whose look is kept. An element is known by its place
     * among the elements of its kind in the page. A page with other data may
     * have other elements at these places: what does not fit is left out.
     */
    const KINDS = { tabs: 'pp-tabs', sections: 'details', tables: 'table.pp-sortable' };

    /** By kind, then by place: the number of the tab, whether the section is open, column and direction. */
    const view = { tabs: {}, sections: {}, tables: {} };

    /** Until the page is put back, nothing is noted: an element that sets itself up is not a change. */
    let isPutBack = false;

    /**
     * Notes how an element looks now and reports it.
     *
     * @param {string} kind a key of KINDS
     * @param {*} look undefined if the element looks the way it is written
     */
    function note(kind, element, look) {
        if (!isPutBack) {
            return;
        }

        const place = Array.from(document.querySelectorAll(KINDS[kind])).indexOf(element);
        if (place < 0 || JSON.stringify(view[kind][place]) === JSON.stringify(look)) {
            return;
        }

        if (look === undefined) {
            delete view[kind][place];
        } else {
            view[kind][place] = look;
        }

        if (typeof window.ppSaveView === 'function') {
            window.ppSaveView(JSON.stringify(view));
        }
    }

    /**
     * Gives every element of a kind the look that was kept for its place.
     *
     * @param {function(Element, *): boolean} put sets the look; false if it does not fit the element
     */
    function putBack(kind, put) {
        const kept = window.ppView && window.ppView[kind];
        if (!kept || typeof kept !== 'object') {
            return;
        }

        document.querySelectorAll(KINDS[kind]).forEach((element, place) => {
            if (Object.prototype.hasOwnProperty.call(kept, place) && put(element, kept[place])) {
                view[kind][place] = kept[place];
            }
        });
    }

    class PpTabs extends HTMLElement {
        connectedCallback() {
            if (this.bar) {
                return;
            }

            this.tabs = Array.from(this.children).filter((child) => child.localName === 'pp-tab');

            this.bar = document.createElement('div');
            this.bar.className = 'pp-tabs-bar';
            this.bar.setAttribute('role', 'tablist');

            // without a group in it, the buttons stand in the bar itself
            const isGrouped = this.tabs.some((tab) => tab.hasAttribute('group'));
            this.bar.classList.toggle('pp-tabs-grouped', isGrouped);
            let last = null;

            /** Where the button of a tab stands: under the name of its group, with those before it of the same one. */
            const placeOf = (tab) => {
                const name = tab.getAttribute('group') || '';

                if (!isGrouped) {
                    return this.bar;
                }
                if (!last || last.name !== name) {
                    const group = document.createElement('div');
                    const heading = document.createElement('span');
                    const buttons = document.createElement('div');

                    group.className = 'pp-tabs-group';
                    heading.className = 'pp-tabs-group-name';
                    heading.textContent = name;
                    buttons.className = 'pp-tabs-group-tabs';
                    // the buttons stay the tabs of the bar for who cannot see it
                    [group, buttons].forEach((element) => element.setAttribute('role', 'presentation'));
                    group.append(heading, buttons);
                    this.bar.appendChild(group);
                    last = { name: name, buttons: buttons };
                }
                return last.buttons;
            };

            this.buttons = this.tabs.map((tab, index) => {
                const button = document.createElement('button');
                button.type = 'button';
                button.textContent = tab.getAttribute('label') || String(index + 1);
                button.setAttribute('role', 'tab');
                button.addEventListener('click', () => this.select(index));
                button.addEventListener('keydown', (event) => this.onKey(event, index));
                tab.setAttribute('role', 'tabpanel');
                placeOf(tab).appendChild(button);
                return button;
            });

            this.insertBefore(this.bar, this.firstChild);

            const preselected = this.tabs.findIndex((tab) => tab.hasAttribute('selected'));
            this.select(preselected >= 0 ? preselected : 0);
        }

        select(index) {
            this.tabs.forEach((tab, i) => {
                const selected = i === index;
                tab.hidden = !selected;
                this.buttons[i].setAttribute('aria-selected', String(selected));
                this.buttons[i].tabIndex = selected ? 0 : -1;
            });

            const shown = this.tabs[index];
            if (shown) {
                shown.dispatchEvent(new CustomEvent(TAB_SHOWN, { bubbles: true }));
                note('tabs', this, index);
            }
        }

        onKey(event, index) {
            const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
            if (!step) {
                return;
            }

            const next = (index + step + this.tabs.length) % this.tabs.length;
            this.select(next);
            this.buttons[next].focus();
            event.preventDefault();
        }
    }

    customElements.define('pp-tabs', PpTabs);

    /** On <html> while a window of a <pp-dialog> is shown; see pp-elements.css. */
    const DIALOG_SHOWN = 'pp-dialog-shown';

    /**
     * A button. A click on it shows the content of the element in a window
     * above the page; the page behind it cannot be used until the window is
     * closed: with its button or with a click beside it. Escape closes it in
     * a browser, but Portfolio Performance does not hand that key to the page.
     */
    class PpDialog extends HTMLElement {
        connectedCallback() {
            if (this.dialog) {
                return;
            }

            const heading = this.getAttribute('heading') || '';

            const title = document.createElement('h2');
            title.textContent = heading;

            const close = document.createElement('button');
            close.type = 'button';
            close.className = 'pp-button';
            close.textContent = this.getAttribute('close-label') || 'Close';
            close.addEventListener('click', () => this.hide());

            const head = document.createElement('div');
            head.className = 'pp-dialog-head';
            head.append(title, close);

            const content = document.createElement('div');
            content.className = 'pp-dialog-content';
            content.append(...Array.from(this.childNodes));

            // part of the page itself, not of the place of the button: a window in
            // a cell of a table would be written like the cell
            this.dialog = document.createElement('dialog');
            this.dialog.className = 'pp-dialog';
            this.dialog.append(head, content);
            // the window fills the dialog, so only a click beside it hits the dialog itself
            this.dialog.addEventListener('click', (event) => {
                if (event.target === this.dialog) {
                    this.hide();
                }
            });
            // however it was closed: a browser closes it on Escape by itself
            this.dialog.addEventListener('close', () => document.documentElement.classList.remove(DIALOG_SHOWN));
            document.body.appendChild(this.dialog);

            const open = document.createElement('button');
            open.type = 'button';
            open.className = 'pp-button';
            open.textContent = this.getAttribute('label') || heading;
            open.addEventListener('click', () => this.show());
            this.appendChild(open);
        }

        /** Opens the window. Scripts of plugins may call it, for a button of their own. */
        show() {
            if (typeof this.dialog.showModal === 'function') {
                this.dialog.showModal();
            } else {
                // a browser without windows above the page shows it inside the page
                this.dialog.setAttribute('open', '');
            }

            document.documentElement.classList.add(DIALOG_SHOWN);

            // for elements in the window that measure themselves
            this.dialog.dispatchEvent(new CustomEvent(TAB_SHOWN, { bubbles: true }));
        }

        hide() {
            if (typeof this.dialog.close === 'function') {
                this.dialog.close();
            } else {
                this.dialog.removeAttribute('open');
                document.documentElement.classList.remove(DIALOG_SHOWN);
            }
        }
    }

    customElements.define('pp-dialog', PpDialog);

    /** Two arrows that point away from each other, in a square of 16 x 16. */
    const EXPAND = 'M10 2h4v4M14 2 9.5 6.5M6 14H2v-4M2 14l4.5-4.5';

    /**
     * A field for a text that can be long: a <textarea> that shows one line of
     * it, and a button that shows all of it in a window. What is typed into the
     * window is written into the field, which fires "input" and "change" as if it
     * was typed there: a script of a plugin only knows the field.
     */
    class PpLongText extends HTMLElement {
        connectedCallback() {
            const field = this.querySelector('textarea');
            if (this.field || !field) {
                return;
            }

            this.field = field;
            // A text that was set before the field was part of the page is kept line by line by the browser of
            // Portfolio Performance, which then shows its first line only. Set again, it shows the first words.
            if (/[\r\n]/.test(field.value)) {
                const text = field.value;
                field.value = '';
                field.value = text;
            }
            field.addEventListener('keydown', (event) => {
                // the next line cannot be seen here; while a sign is put together, the key ends that
                if (event.key === 'Enter' && !event.isComposing) {
                    event.preventDefault();
                }
            });
            // the first words again, wherever the typing ended
            field.addEventListener('blur', () => field.scrollTo(0, 0));

            const label = this.getAttribute('label') || 'Expand';
            const icon = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
            const arrows = document.createElementNS('http://www.w3.org/2000/svg', 'path');
            icon.setAttribute('viewBox', '0 0 16 16');
            icon.setAttribute('aria-hidden', 'true');
            arrows.setAttribute('d', EXPAND);
            icon.appendChild(arrows);

            const open = document.createElement('button');
            open.type = 'button';
            open.className = 'pp-button pp-long-text-open';
            open.title = label;
            open.setAttribute('aria-label', label);
            open.appendChild(icon);
            open.addEventListener('click', () => this.show());
            this.appendChild(open);
        }

        /** Opens the window. It is made with the first click: a page can have thousands of these fields. */
        show() {
            if (!this.window) {
                const heading = this.getAttribute('heading') || '';

                this.area = document.createElement('textarea');
                this.area.className = 'pp-input pp-long-text-all';
                this.area.setAttribute('aria-label', heading);
                ['input', 'change'].forEach((name) => this.area.addEventListener(name, () => {
                    this.field.value = this.area.value;
                    this.field.dispatchEvent(new Event(name, { bubbles: true }));
                }));

                // without a button of its own: the one of this element opens it
                this.window = document.createElement('pp-dialog');
                this.window.hidden = true;
                this.window.setAttribute('heading', heading);
                if (this.hasAttribute('close-label')) {
                    this.window.setAttribute('close-label', this.getAttribute('close-label'));
                }
                this.window.appendChild(this.area);
                // at the end of the page: the text of its button is then no part of a cell of a table
                document.body.appendChild(this.window);
            }

            this.area.value = this.field.value;
            this.window.show();
            this.area.focus();
        }
    }

    customElements.define('pp-long-text', PpLongText);

    /**
     * Fired on a <table class="pp-sortable"> when a heading was clicked,
     * before the rows are sorted. "detail" has the number of the column,
     * counted from 0, and the direction: "ascending", "descending" or, for
     * the order the rows had before, "none". A script that calls
     * preventDefault() sorts the table itself: the headings are marked, the
     * rows are left alone. That is for a table that shows only a part of
     * its rows.
     */
    const SORT = 'pp-sort';

    const ASCENDING = 'ascending';
    const DESCENDING = 'descending';
    const UNSORTED = 'none';

    /** The place a row had before the table was sorted. */
    const PLACE = 'ppPlace';

    /** Text in the order of the language, "a" beside "A" and "ä", and "2" before "10". */
    const TEXT_ORDER = new Intl.Collator(undefined, { numeric: true, sensitivity: 'base' });

    /** What a cell is sorted by: its "data-sort" or else its text. */
    function sortValue(row, column) {
        const cell = row.cells[column];
        if (!cell) {
            return '';
        }
        return (cell.dataset.sort === undefined ? cell.textContent : cell.dataset.sort).trim();
    }

    function isNumber(text) {
        return text !== '' && Number.isFinite(Number(text));
    }

    /**
     * Sorts the rows of one <tbody>. A column is sorted as numbers if every
     * value in it is one, else as text. Rows without a value come last in
     * both directions, and rows with the same value stay in the order they
     * had before the table was sorted.
     */
    function sortRows(body, column, direction) {
        const rows = Array.from(body.rows).map((row) => ({
            row: row,
            place: Number(row.dataset[PLACE]),
            value: sortValue(row, column)
        }));

        const numeric = rows.every((entry) => entry.value === '' || isNumber(entry.value));
        const sign = direction === DESCENDING ? -1 : 1;

        rows.sort((a, b) => {
            if (direction === UNSORTED || a.value === b.value) {
                return a.place - b.place;
            }
            if (a.value === '' || b.value === '') {
                return a.value === '' ? 1 : -1;
            }

            const order = numeric ? Number(a.value) - Number(b.value) : TEXT_ORDER.compare(a.value, b.value);
            return sign * order || a.place - b.place;
        });

        body.append(...rows.map((entry) => entry.row));
    }

    /** The headings of a table, without those of a table inside one of its cells. */
    function headingsOf(table) {
        return Array.from(table.querySelectorAll('thead th')).filter((heading) => heading.closest('table') === table);
    }

    /**
     * Marks the heading and sorts the rows, unless a script of the page
     * does that itself.
     *
     * @param {string} direction ASCENDING, DESCENDING or UNSORTED
     */
    function sortTable(table, heading, direction) {
        const headings = headingsOf(table);
        const wasSorted = headings.some((other) => other.hasAttribute('aria-sort'));

        const sortsRows = table.dispatchEvent(new CustomEvent(SORT, {
            bubbles: true,
            cancelable: true,
            detail: { column: heading.cellIndex, direction: direction }
        }));

        for (const other of headings) {
            other.removeAttribute('aria-sort');
        }
        if (direction !== UNSORTED) {
            heading.setAttribute('aria-sort', direction);
        }

        note('tables', table, direction === UNSORTED ? undefined
            : { column: heading.cellIndex, direction: direction });

        if (!sortsRows) {
            return;
        }

        for (const body of table.tBodies) {
            // the rows may have changed since the table was last put back
            if (!wasSorted) {
                Array.from(body.rows).forEach((row, index) => { row.dataset[PLACE] = String(index); });
            }
            sortRows(body, heading.cellIndex, direction);
        }
    }

    // one listener for the page: a table that a script adds later is sorted as well
    document.addEventListener('click', (event) => {
        const clicked = event.target instanceof Element ? event.target : null;
        const heading = clicked ? clicked.closest('th') : null;
        const table = heading ? heading.closest('table') : null;

        if (!table || !table.classList.contains('pp-sortable') || !heading.closest('thead')) {
            return;
        }
        // a field or a button inside a heading keeps its own click
        if (clicked.closest('button, input, select, textarea, a')) {
            return;
        }

        const before = heading.getAttribute('aria-sort');
        sortTable(table, heading, before === ASCENDING ? DESCENDING : before === DESCENDING ? UNSORTED : ASCENDING);
    });

    // --------------------------------------------------------------- copy

    /** Milliseconds a button shows whether its text was copied. */
    const COPIED = 1500;

    /**
     * Puts a text on the clipboard. A page inside Portfolio Performance has
     * no address, so the browser does not offer it "navigator.clipboard".
     *
     * @returns {boolean} whether the browser did it
     */
    function copy(text) {
        const focused = document.activeElement;
        const field = document.createElement('textarea');
        field.value = text;
        field.readOnly = true;
        field.style.cssText = 'position: fixed; top: 0; left: 0; opacity: 0;';

        // behind a window of a <pp-dialog> nothing can be selected
        (document.querySelector('dialog[open]') || document.body).appendChild(field);
        field.select();

        let isCopied = false;
        try {
            isCopied = document.execCommand('copy');
        } catch (error) {
            // shown by the button
        }

        field.remove();
        if (focused instanceof HTMLElement) {
            focused.focus({ preventScroll: true });
        }
        return isCopied;
    }

    // one listener for the page: a button that a script adds later copies as well
    document.addEventListener('click', (event) => {
        const button = event.target instanceof Element ? event.target.closest('.pp-copy') : null;
        if (!button) {
            return;
        }

        button.dataset.copied = copy(button.textContent) ? 'yes' : 'no';
        setTimeout(() => delete button.dataset.copied, COPIED);
    });

    // "toggle" does not rise through the page, so it is caught on its way down
    document.addEventListener('toggle', (event) => {
        if (event.target instanceof HTMLDetailsElement) {
            note('sections', event.target, event.target.open);
        }
    }, true);

    /** Puts the page back the way it was left, as far as that still fits. */
    function putPageBack() {
        // a tab first: what is inside it is then put back in a tab that is shown
        putBack('tabs', (tabs, index) => {
            const fits = Number.isInteger(index) && Array.isArray(tabs.tabs) && index >= 0 && index < tabs.tabs.length;
            if (fits) {
                tabs.select(index);
            }
            return fits;
        });

        putBack('sections', (section, open) => {
            const fits = typeof open === 'boolean';
            if (fits) {
                section.open = open;
            }
            return fits;
        });

        putBack('tables', (table, sorting) => {
            const heading = sorting ? headingsOf(table).find((other) => other.cellIndex === sorting.column) : null;
            const fits = Boolean(heading) && (sorting.direction === ASCENDING || sorting.direction === DESCENDING);
            if (fits) {
                sortTable(table, heading, sorting.direction);
            }
            return fits;
        });

        isPutBack = true;
    }

    // not before the scripts of the page have run: a script may build the elements
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', putPageBack);
    } else {
        putPageBack();
    }
})();
