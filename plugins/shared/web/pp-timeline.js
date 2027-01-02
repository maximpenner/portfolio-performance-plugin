/*
 * <pp-timeline>: entries on a time axis, one row per group.
 *
 * - zoom with the mouse wheel or the buttons, drag to move. At first all
 *   entries are shown, with some room on both sides; that is also as far
 *   as zooming out goes.
 * - entries are shown as circles with a number: how many entries are at that
 *   place. Zooming in splits a circle up, down to circles with a 1. The
 *   library gets these circles, not the entries: it is slow with thousands
 *   of entries, and it never has more than some hundred circles to draw.
 * - hovering over a circle lists its entries
 * - a click on a circle shows the details of its entry below the timeline,
 *   or the list of its entries, from which one can be picked; a double
 *   click zooms in to its entries
 * - a click anywhere else in the page takes the details away again
 *
 * The element is filled from a JSON block inside it:
 *
 * <pp-timeline>
 *   <script type="application/json">
 *   {
 *     "locale": "en",
 *     "groups": [ { "id": "purchase", "label": "Purchases", "color": "green" } ],
 *     "items": [ {
 *         "id": "1", "group": "purchase", "start": "2019-01-07T00:00:00",
 *         "label": "name of the entry in lists", "when": "2019-01-07",
 *         "title": "heading of the details",
 *         "details": [ [ "Shares", "24" ], [ "Amount", "2,946.83 EUR" ], [ "Number", "4711", "copy" ] ]
 *     } ],
 *     "labels": { "hint": "..." }
 *   }
 *   </script>
 * </pp-timeline>
 *
 * All texts are plain text, never HTML. "labels" is optional and replaces the
 * English texts in DEFAULT_LABELS.
 *
 * Needs vendor/vis-timeline and pp-elements (script and style of both) and
 * pp-timeline.css. Include this file at the end of <body>.
 */
(function () {
    'use strict';

    const DEFAULT_LABELS = {
        zoomIn: 'Zoom in',
        zoomOut: 'Zoom out',
        showAll: 'Show all',
        usage: 'Scroll to zoom, drag to move.',
        hint: 'Hover over a number to list its entries, click it for details.',
        entries: '{count} entries',
        more: '{count} more',
        zoomToEntries: 'Zoom to these entries',
        backToList: 'Back to the list',
        copy: 'Click to copy',
        when: 'Date',
        group: 'Type',
        entry: 'Entry',
        missingLibrary: 'The timeline cannot be shown: vis-timeline is not part of this page.',
    };

    const DAY = 24 * 60 * 60 * 1000;
    const TAB_SHOWN = 'pp-tab-shown';

    /** On the canvas while the timeline is not drawn completely; hides it. */
    const DRAWING = 'pp-timeline-drawing';

    /**
     * Entries of a row that are closer together than this share a circle. A
     * circle with a number of one or two digits is as wide, with the gap to
     * the next one.
     */
    const CIRCLE_PIXELS = 44;

    /** What every further digit adds to the width of a circle. */
    const DIGIT_PIXELS = 8;

    /** How long after a click a second one makes a double click of the two; the library has the same time. */
    const DOUBLE_CLICK_MILLIS = 300;

    /** A mouse that moved further than this between press and release has dragged, not clicked. */
    const CLICK_PIXELS = 5;

    /** A list that is hovered over must stay readable; the click shows all entries. */
    const MAX_HOVERED = 12;

    let instances = 0;

    function create(tag, className, text) {
        const element = document.createElement(tag);
        if (className) {
            element.className = className;
        }
        if (text !== undefined) {
            element.textContent = text;
        }
        return element;
    }

    function escapeHtml(text) {
        return create('span', null, String(text)).innerHTML;
    }

    /**
     * @returns {Map<string, Array<{time: number, entry: object}>>} the entries
     *          of each group, oldest first; an entry without a time is left out
     */
    function rowsOf(items) {
        const rows = new Map();

        items.forEach((entry) => {
            const time = new Date(entry.start).getTime();
            if (isNaN(time)) {
                return;
            }
            if (!rows.has(entry.group)) {
                rows.set(entry.group, []);
            }
            rows.get(entry.group).push({ time: time, entry: entry });
        });

        rows.forEach((row) => row.sort((a, b) => a.time - b.time));
        return rows;
    }

    /**
     * The circles of one row. A circle begins with the first entry that is in
     * no circle yet and takes every entry less than "reach" after it, so the
     * circles of a zoom level are the same wherever the window is. It stands
     * in the middle of its entries, or "reach" after the circle before it if
     * that is later: two circles are never closer than that.
     *
     * @param {Array<{time: number, entry: object}>} row oldest first
     * @param {number} reach in milliseconds
     * @returns {Array<{first: number, count: number, time: number}>} first is
     *          the place of the first entry in the row
     */
    function circlesOf(row, reach) {
        const circles = [];
        let first = 0;
        let before = -Infinity;

        while (first < row.length) {
            let next = first + 1;
            while (next < row.length && row[next].time - row[first].time < reach) {
                next++;
            }

            const middle = (row[first].time + row[next - 1].time) / 2;
            before = Math.max(middle, before + reach);
            circles.push({ first: first, count: next - first, time: before });
            first = next;
        }

        return circles;
    }

    /**
     * The circles of one row at a zoom level. They are further apart if a
     * number has more than two digits, so that its circle has room.
     *
     * @param {Array<{time: number, entry: object}>} row oldest first
     * @param {number} pixel the time one pixel stands for, in milliseconds
     */
    function circlesAt(row, pixel) {
        let digits = 2;

        for (;;) {
            const circles = circlesOf(row, pixel * (CIRCLE_PIXELS + (digits - 2) * DIGIT_PIXELS));
            const most = circles.reduce((count, circle) => Math.max(count, circle.count), 0);
            if (String(most).length <= digits) {
                return circles;
            }
            digits = String(most).length;
        }
    }

    class PpTimeline extends HTMLElement {
        connectedCallback() {
            if (this.root) {
                return;
            }

            const source = this.querySelector('[type="application/json"]');
            const data = source ? JSON.parse(source.textContent) : {};

            this.labels = Object.assign({}, DEFAULT_LABELS, data.labels);
            this.groups = new Map((data.groups || []).map((group) => [group.id, group]));
            this.rows = rowsOf(data.items || []);
            this.uid = 'pp-timeline-' + ++instances;

            this.root = create('div', 'pp-timeline ' + this.uid);
            this.toolbar = create('div', 'pp-timeline-toolbar');
            this.canvas = create('div', 'pp-timeline-canvas');
            this.details = create('div', 'pp-panel pp-timeline-details');
            this.hovered = create('div', 'pp-timeline-hovered');
            this.hovered.hidden = true;
            this.root.append(this.toolbar, this.canvas, this.details, this.hovered);
            this.appendChild(this.root);

            this.showHint();

            if (typeof vis === 'undefined' || !vis.Timeline) {
                this.canvas.appendChild(create('p', 'pp-notice pp-notice-error', this.labels.missingLibrary));
                return;
            }

            this.createGroupColors();
            this.createTimeline(data.locale);
            this.createToolbar();

            this.deselectOnClickElsewhere();
            this.redrawWhenShown();
        }

        redrawWhenShown() {
            // a timeline inside a hidden tab or a closed section has no width yet
            const shown = () => this.timeline.redraw();

            if (typeof ResizeObserver === 'function') {
                // whatever hides the element: it gets a width when it is shown
                let hadWidth = this.canvas.offsetWidth > 0;
                new ResizeObserver(() => {
                    const hasWidth = this.canvas.offsetWidth > 0;
                    if (hasWidth && !hadWidth) {
                        shown();
                    }
                    hadWidth = hasWidth;
                }).observe(this.canvas);
                return;
            }

            // a browser without it: at least the tabs say when they show something
            document.addEventListener(TAB_SHOWN, (event) => {
                if (event.target.contains(this)) {
                    shown();
                }
            });
        }

        /* --------------------------------------------------------- setup */

        /** One style rule per group, so that entries and numbers share the color of their row. */
        createGroupColors() {
            const rules = [];
            let index = 0;

            this.groupClasses = new Map();
            this.groups.forEach((group, id) => {
                const className = this.uid + '-group-' + index++;
                this.groupClasses.set(id, className);
                const color = window.ppColor(group.color);
                if (color) {
                    rules.push('.' + className + '{--ppe-timeline-color:' + color + '}');
                }
            });

            const style = create('style', null, rules.join('\n'));
            this.root.appendChild(style);
        }

        createTimeline(locale) {
            const groups = Array.from(this.groups.values()).map((group, order) => ({
                id: group.id,
                content: escapeHtml(group.label),
                className: this.groupClasses.get(group.id),
                order: order,
            }));

            const rows = Array.from(this.rows.values());
            const first = rows.length ? Math.min.apply(null, rows.map((row) => row[0].time)) : Date.now() - 365 * DAY;
            const last = rows.length ? Math.max.apply(null, rows.map((row) => row[row.length - 1].time)) : Date.now();
            const padding = Math.max((last - first) * 0.1, 30 * DAY);

            // all entries with room on both sides: what is shown at first, and the
            // widest view there is
            this.whole = { start: first - padding, end: last + padding };

            const options = {
                type: 'box',
                align: 'center',
                // the circles of a row never overlap, see circlesOf()
                stack: false,
                selectable: true,
                multiselect: false,
                orientation: { axis: 'top', item: 'top' },
                margin: { axis: 8, item: { horizontal: 4, vertical: 6 } },
                showCurrentTime: false,
                // the tooltip of the library cannot leave the frame of the
                // timeline, which is too low for a list; see showHovered()
                showTooltips: false,
                // without them the library would begin with the entries alone, closer than the widest view
                start: this.whole.start,
                end: this.whole.end,
                min: this.whole.start,
                max: this.whole.end,
                zoomMin: 7 * DAY,
                zoomMax: this.whole.end - this.whole.start,
            };

            // the bundled library knows only some languages; stay with English otherwise
            const language = String(locale || 'en').toLowerCase().split(/[-_]/)[0];
            if (vis.moment && vis.moment.locales().indexOf(language) >= 0) {
                options.locale = language;
                options.locales = { [language]: {} };
            }

            // what the library draws, by id; see placeCircles()
            this.circles = new Map();
            this.drawn = new vis.DataSet();
            this.placedFor = '';

            this.canvas.classList.add(DRAWING);
            this.timeline = new vis.Timeline(this.canvas, this.drawn, new vis.DataSet(groups), options);

            // The library shows itself only after its window has changed once, if a window is
            // given as above. Nothing changes it here, and the library would wait for its own
            // check of its size, up to a second later. This is the mark it waits for.
            this.timeline.initialRangeChangeDone = true;

            this.timeline.on('click', (properties) => this.onClick(properties));
            this.timeline.on('doubleClick', (properties) => this.onDoubleClick(properties));
            this.timeline.on('itemover', (properties) => this.showHovered(properties));
            this.timeline.on('itemout', () => this.hideHovered());
            this.timeline.on('rangechange', () => {
                this.hideHovered();
                this.placeCircles();
            });
            this.timeline.on('changed', () => this.onDrawn());
        }

        /**
         * After every drawing of the library: its first one has no circles yet,
         * because only then is known how wide the rows are. The timeline stays
         * hidden until the circles are drawn as well.
         */
        onDrawn() {
            const isChanged = this.placeCircles();

            if (this.placedFor && !isChanged) {
                this.canvas.classList.remove(DRAWING);
            }
        }

        /**
         * Hands the library the circles for the window it shows, and for as
         * much again on both sides, so that dragging does not run into nothing.
         *
         * @returns {boolean} true if the circles are others than before
         */
        placeCircles() {
            const rows = this.canvas.querySelector('.vis-panel.vis-center');
            const width = rows ? rows.clientWidth : 0;
            if (!width) {
                // in a hidden tab or a closed section; see redrawWhenShown()
                return false;
            }

            const shown = this.timeline.getWindow();
            const start = shown.start.getTime();
            const length = shown.end.getTime() - start;

            const placedFor = [start, length, width].join('/');
            if (placedFor === this.placedFor) {
                return false;
            }
            this.placedFor = placedFor;

            const from = start - length;
            const to = start + 2 * length;
            const circles = new Map();

            this.rows.forEach((row, group) => {
                circlesAt(row, length / width).forEach((circle) => {
                    if (circle.time < from || circle.time > to) {
                        return;
                    }
                    // the same entries at the same place have the same id at every zoom level: the
                    // library keeps their circle
                    const id = [group, circle.first, circle.count, Math.round(circle.time)].join('/');
                    circles.set(id, Object.assign({ id: id, group: group }, circle));
                });
            });

            const gone = Array.from(this.circles.keys()).filter((id) => !circles.has(id));
            const added = Array.from(circles.values())
                .filter((circle) => !this.circles.has(circle.id))
                .map((circle) => ({
                    id: circle.id,
                    group: circle.group,
                    start: new Date(circle.time),
                    content: String(circle.count),
                }));

            this.circles = circles;
            this.drawn.remove(gone);
            this.drawn.add(added);

            return gone.length > 0 || added.length > 0;
        }

        /** Shows the time of these entries, with some room on both sides. */
        zoomTo(entries) {
            if (!entries.length) {
                return;
            }

            const times = entries.map((entry) => new Date(entry.start).getTime());
            const first = Math.min.apply(null, times);
            const last = Math.max.apply(null, times);
            const padding = Math.max((last - first) * 0.2, 4 * DAY);

            this.timeline.setWindow(first - padding, last + padding);
        }

        createToolbar() {
            const button = (text, title, action) => {
                const element = create('button', 'pp-button', text);
                element.type = 'button';
                element.title = title;
                element.addEventListener('click', action);
                this.toolbar.appendChild(element);
            };

            button('\u2212', this.labels.zoomOut, () => this.timeline.zoomOut(0.5));
            button('+', this.labels.zoomIn, () => this.timeline.zoomIn(0.5));
            button(this.labels.showAll, this.labels.showAll, () => this.showAll());
            this.toolbar.appendChild(create('span', 'pp-muted', this.labels.usage));
        }

        /** Zooms out as far as it goes. */
        showAll() {
            this.timeline.setWindow(this.whole.start, this.whole.end);
        }

        /* --------------------------------------------------------- hover */

        /** Lists the entries of the circle under the mouse, next to the circle. */
        showHovered(properties) {
            const circle = properties.event.target.closest('.vis-item');
            const entries = this.entriesOf(properties.item);
            if (!circle || !entries.length) {
                return;
            }

            const lines = [];
            entries.slice(0, MAX_HOVERED).forEach((entry) => {
                lines.push(create('span', 'pp-muted', entry.when), create('span', null, entry.label));
            });
            if (entries.length > MAX_HOVERED) {
                const more = this.labels.more.replace('{count}', entries.length - MAX_HOVERED);
                lines.push(create('span'), create('span', 'pp-muted', more));
            }

            this.hovered.replaceChildren.apply(this.hovered, lines);
            this.hovered.hidden = false;

            // below the circle, or above it if there is no room; never outside the window
            const gap = 6;
            const edge = 8;
            const at = circle.getBoundingClientRect();
            const width = this.hovered.offsetWidth;
            const height = this.hovered.offsetHeight;

            const left = at.left + at.width / 2 - width / 2;
            const below = at.bottom + gap;
            const above = at.top - gap - height;
            const top = below + height > window.innerHeight - edge && above >= edge ? above : below;

            this.hovered.style.left = Math.max(edge, Math.min(left, window.innerWidth - width - edge)) + 'px';
            this.hovered.style.top = top + 'px';
        }

        hideHovered() {
            this.hovered.hidden = true;
        }

        /* ------------------------------------------------------- details */

        onClick(properties) {
            if (properties.what !== 'item' || properties.item === null) {
                return;
            }

            this.hideHovered();

            const entries = this.entriesOf(properties.item);
            if (entries.length === 1) {
                this.showEntry(entries[0], null);
            } else {
                this.showEntries(entries);
            }
        }

        onDoubleClick(properties) {
            const entries = this.entriesOf(properties.item);
            if (!entries.length) {
                return;
            }

            // its first click wants to show the details; stay at the timeline, which changes now
            clearTimeout(this.revealing);
            this.zoomTo(entries);
        }

        /**
         * A click on nothing in particular takes the details away. A circle
         * has its own click, in the details one reads and picks, and a button
         * has its own purpose: they zoom, or lead to another tab.
         */
        deselectOnClickElsewhere() {
            let pressed = null;

            document.addEventListener('pointerdown', (event) => {
                pressed = { x: event.clientX, y: event.clientY };
            }, true);

            document.addEventListener('click', (event) => {
                const isDragged = pressed !== null
                    && Math.hypot(event.clientX - pressed.x, event.clientY - pressed.y) > CLICK_PIXELS;
                // in a hidden tab: the click is meant for what is shown there
                const isHidden = this.canvas.offsetWidth === 0;
                // as it was when clicked: the click may have replaced the details since
                const isTaken = event.composedPath().some((part) => part === this.details
                    || (part instanceof Element && part.matches('.vis-item, button')));

                if (!isDragged && !isHidden && !isTaken) {
                    this.deselect();
                }
            });
        }

        deselect() {
            clearTimeout(this.revealing);
            this.timeline.setSelection([]);
            this.showHint();
        }

        /**
         * @param id of a circle, see placeCircles()
         * @returns the entries of the circle, newest first; none if there is no such circle
         */
        entriesOf(id) {
            const circle = this.circles.get(id);
            if (!circle) {
                return [];
            }

            const row = this.rows.get(circle.group);
            return row.slice(circle.first, circle.first + circle.count).map((place) => place.entry).reverse();
        }

        showHint() {
            this.details.replaceChildren(create('p', 'pp-muted', this.labels.hint));
        }

        /**
         * @param entry the entry to show
         * @param list the entries of the number it was picked from, or null
         */
        showEntry(entry, list) {
            const content = [];

            if (list) {
                const back = create('button', 'pp-button', this.labels.backToList);
                back.type = 'button';
                back.addEventListener('click', () => this.showEntries(list));
                content.push(back);
            }

            content.push(create('h3', null, entry.title || entry.label));

            const values = create('dl', 'pp-key-values');
            (entry.details || []).forEach((line) => {
                const value = create('dd');
                if (line[2] === 'copy') {
                    const button = create('button', 'pp-copy', line[1]);
                    button.type = 'button';
                    button.title = this.labels.copy;
                    value.appendChild(button);
                } else {
                    value.textContent = line[1];
                }
                values.append(create('dt', null, line[0]), value);
            });
            content.push(values);

            this.details.replaceChildren.apply(this.details, content);
            this.revealDetails();
        }

        showEntries(entries) {
            if (!entries.length) {
                this.showHint();
                return;
            }

            const count = this.labels.entries.replace('{count}', entries.length);
            const range = entries[entries.length - 1].when + ' \u2013 ' + entries[0].when;
            const heading = create('h3', null, count + ' \u00b7 ' + range);

            const zoom = create('button', 'pp-button', this.labels.zoomToEntries);
            zoom.type = 'button';
            zoom.addEventListener('click', () => this.zoomTo(entries));

            const table = create('table', 'pp-table');
            const head = table.createTHead().insertRow();
            [this.labels.when, this.labels.group, this.labels.entry].forEach((text) => {
                head.appendChild(create('th', null, text));
            });

            const body = table.createTBody();
            entries.forEach((entry) => {
                const group = this.groups.get(entry.group);
                const row = body.insertRow();
                row.dataset.ppAction = 'show';
                row.append(
                    create('td', null, entry.when),
                    create('td', null, group ? group.label : ''),
                    create('td', null, entry.label)
                );
                row.addEventListener('click', () => this.showEntry(entry, entries));
            });

            this.details.replaceChildren(heading, zoom, table);
            this.revealDetails();
        }

        /**
         * The details are below the timeline and may be outside the visible
         * part of the page. They are scrolled to only when no second click
         * can follow: it would not find the circle where it was.
         */
        revealDetails() {
            clearTimeout(this.revealing);
            this.revealing = setTimeout(() => {
                this.details.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
            }, DOUBLE_CLICK_MILLIS);
        }
    }

    customElements.define('pp-timeline', PpTimeline);
})();
