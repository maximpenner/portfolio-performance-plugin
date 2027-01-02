/*
 * <pp-sankey>: a Sankey diagram. Columns of blocks, and bands that lead from
 * the blocks of one column to those of the next.
 *
 * - a block is as tall as its value. A band has a width at each of its ends,
 *   so it can become wider or narrower on its way
 * - a band without a block at one end comes out of nothing or goes into it: it
 *   fades in or out
 * - hovering shows the details of a block or a band, and brings out everything
 *   that has the same "trace"
 * - the button below the diagram shows the values of the blocks as a table
 * - drawn when it becomes visible, so it can be inside a tab or a section that
 *   is closed at first. With many columns it is wider than the page and scrolls;
 *   it shows the last columns at first
 * - the colors are those of the palette in pp-elements.css; the rest follows the
 *   theme of Portfolio Performance
 *
 * The element is filled from a JSON block inside it:
 *
 * <pp-sankey>
 *   <script type="application/json">
 *   {
 *     "title": "Where the shares are",
 *     "columns": [ "2023", "2024" ],
 *     "blocks": [
 *       { "id": "a", "column": 0, "group": "Depot A", "label": "Example AG", "value": 1000,
 *         "color": "blue", "trace": "example", "details": [ [ "Shares", "10" ] ] },
 *       { "id": "b", "column": 1, "group": "Depot A", "label": "Example AG", "value": 1500,
 *         "color": "blue", "trace": "example" }
 *     ],
 *     "bands": [
 *       { "from": "a", "to": "b", "start": 1000, "end": 1200, "label": "Example AG",
 *         "color": "blue", "trace": "example", "details": [ [ "Shares", "10" ] ] },
 *       { "to": "b", "end": 300, "label": "Example AG", "color": "blue", "trace": "example" }
 *     ],
 *     "legend": [ { "label": "Example AG", "color": "blue" } ],
 *     "unit": "EUR",
 *     "decimals": 2,
 *     "format": { "decimalSeparator": ".", "groupingSeparator": "," },
 *     "height": 480,
 *     "lanes": [ "Depot A" ],
 *     "lines": [ "Depot A" ],
 *     "fewestTurns": false,
 *     "labels": { "showTable": "Show as table" }
 *   }
 *   </script>
 * </pp-sankey>
 *
 * Only "columns", "blocks" and "bands" are needed, and of a block "id",
 * "column", "label" and "value". The blocks of a column are drawn in the order
 * in which they are given; those of a group must follow each other, and the name
 * of the group is written above them. "start" is the width of a band at its
 * block "from", and "end" the one at its block "to", both in the unit of the
 * values. A band leads to the next column only. All texts are plain text, never
 * HTML. With "lanes", the names of the groups from the top to the bottom, each
 * group has a lane of its own across all columns, and what it does not need of it
 * stays empty. With "lines", the same names, there is a line between the groups.
 * With "fewestTurns" the groups and blocks are drawn in the order in which the
 * bands turn least, and not in the given one. "labels" replaces the English texts in DEFAULT_LABELS.
 *
 * A script of the page can have another diagram drawn: element.update(config),
 * with what the JSON block holds.
 *
 * Needs vendor/d3-array, vendor/d3-sankey, pp-elements (script and style),
 * pp-sankey-layout.js, pp-sankey-order.js and pp-sankey.css.
 * Include this file at the end of <body>.
 */
(function () {
    'use strict';

    const DEFAULT_LABELS = {
        showTable: 'Show as table',
        showDiagram: 'Show as diagram',
        group: 'Group',
        name: 'Name',
        total: 'Total',
        value: 'Value',
        empty: 'There is nothing to show.',
        missingLibrary: 'The diagram cannot be shown: d3-sankey is not part of this page.',
    };

    const SVG = 'http://www.w3.org/2000/svg';

    // all in pixels
    const LOWEST = 420;
    const HIGHEST = 1100;
    /** of the whole diagram for each block that needs room below the others, if no height is given */
    const ROOM_OF_A_BLOCK = 30;
    const BLOCK_WIDTH = 14;
    const PADDING = 9;
    /** for the name of a column and its total */
    const HEADER = 38;
    /** for the name of the first group */
    const GROUP_ROOM = 20;
    const LEFT = 52;
    /** for the names of the blocks in the last column */
    const RIGHT = 170;
    /** two columns are never closer than this: the diagram scrolls instead */
    const CLOSEST_COLUMNS = 110;
    const NAME_GAP = 6;
    /** a name beside a lower block would touch the one below it */
    const LOWEST_WITH_NAME = 12;
    const POINTER_GAP = 14;
    const EDGE = 8;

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

    function draw(tag, attributes, text) {
        const element = document.createElementNS(SVG, tag);
        Object.keys(attributes).forEach((name) => element.setAttribute(name, attributes[name]));
        if (text !== undefined) {
            element.textContent = text;
        }
        return element;
    }

    /** Figures as Portfolio Performance writes them. */
    function formatter(config) {
        const marks = Object.assign({ decimalSeparator: '.', groupingSeparator: ',' }, config.format);
        const decimals = config.decimals === undefined ? 2 : config.decimals;

        return function (value) {
            const parts = Math.abs(value).toFixed(decimals).split('.');
            const whole = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, marks.groupingSeparator);
            const text = parts.length > 1 ? whole + marks.decimalSeparator + parts[1] : whole;
            return (value < 0 && /[1-9]/.test(text) ? '\u2212' : '') + text + (config.unit ? ' ' + config.unit : '');
        };
    }

    /** From the left side of one column to that of the next. */
    function stepOf(area, count) {
        return count > 1 ? (area.right - area.left - area.blockWidth) / (count - 1) : 0;
    }

    /** The outline of a band: level at both ends, with a bend between them. */
    function outline(band) {
        const a = band.left;
        const b = band.right;
        const middle = (a.x + b.x) / 2;
        return 'M' + a.x + ',' + a.top
            + 'C' + middle + ',' + a.top + ' ' + middle + ',' + b.top + ' ' + b.x + ',' + b.top
            + 'L' + b.x + ',' + b.bottom
            + 'C' + middle + ',' + b.bottom + ' ' + middle + ',' + a.bottom + ' ' + a.x + ',' + a.bottom + 'Z';
    }

    /** A line between two groups, from one side of the diagram to the other. */
    function separator(heights, area, width) {
        const step = stepOf(area, heights.length);
        return heights.reduce(function (path, y, column) {
            const x = area.left + column * step;
            const before = x - step + area.blockWidth;
            const middle = (before + x) / 2;
            const way = column
                ? 'C' + middle + ',' + heights[column - 1] + ' ' + middle + ',' + y + ' ' + x + ',' + y
                : 'M0,' + y;
            return path + way + 'H' + (x + area.blockWidth);
        }, '') + 'H' + width;
    }

    class PpSankey extends HTMLElement {
        connectedCallback() {
            if (this.root) {
                return;
            }

            const source = this.querySelector('[type="application/json"]');
            this.uid = 'pp-sankey-' + ++instances;

            this.root = create('div', 'pp-sankey');
            this.heading = this.root.appendChild(create('div', 'pp-sankey-title'));
            this.legend = this.root.appendChild(create('div', 'pp-sankey-legend'));
            this.plot = this.root.appendChild(create('div', 'pp-sankey-plot'));
            this.tableBox = this.root.appendChild(create('div', 'pp-sankey-table'));
            this.tableBox.hidden = true;

            this.toggle = create('button', 'pp-button');
            this.toggle.type = 'button';
            this.toggle.addEventListener('click', () => this.showTable(this.tableBox.hidden));
            const bar = this.root.appendChild(create('div', 'pp-sankey-bar'));
            bar.appendChild(this.toggle);

            this.hovered = this.root.appendChild(create('div', 'pp-sankey-hovered'));
            this.hovered.hidden = true;
            this.appendChild(this.root);

            this.plot.addEventListener('pointermove', (event) => this.onPointer(event));
            this.plot.addEventListener('pointerleave', () => this.leave());
            this.plot.addEventListener('scroll', () => this.leave());

            // whatever hides the element: it gets a width when it is shown
            this.width = 0;
            new ResizeObserver(() => {
                // not at once: drawing changes the height of what is observed
                window.requestAnimationFrame(() => {
                    if (this.plot.clientWidth && this.plot.clientWidth !== this.width) {
                        this.draw();
                    }
                });
            }).observe(this.plot);

            this.update(source ? JSON.parse(source.textContent) : {});
        }

        /** Another diagram, with what the JSON block holds. The view, diagram or table, stays. */
        update(config) {
            this.config = Object.assign({ columns: [], blocks: [], bands: [] }, config);
            this.labels = Object.assign({}, DEFAULT_LABELS, this.config.labels);
            this.write = formatter(this.config);
            this.ordered = null;

            this.heading.textContent = this.config.title || '';
            this.heading.hidden = !this.config.title;
            this.createLegend();
            this.createTable();
            this.showTable(!this.tableBox.hidden);
            this.draw();
        }

        createLegend() {
            const entries = this.config.legend || [];

            this.legend.hidden = !entries.length;
            this.legend.replaceChildren.apply(this.legend, entries.map((entry) => {
                const item = create('span', 'pp-sankey-key');
                const mark = item.appendChild(create('span', 'pp-sankey-mark'));
                mark.style.background = this.colorOf(entry);
                item.append(entry.label);
                return item;
            }));
        }

        colorOf(entry) {
            return window.ppColor(entry.color) || window.ppColor('gray');
        }

        showTable(isShown) {
            this.tableBox.hidden = !isShown;
            this.plot.hidden = isShown;
            this.toggle.textContent = isShown ? this.labels.showDiagram : this.labels.showTable;
            this.leave();
        }

        /* --------------------------------------------------------- table */

        /** One row per name in a group, one column per column of the diagram. */
        createTable() {
            const hasGroups = this.config.blocks.some((block) => block.group);
            const groups = new Map();

            this.config.blocks.forEach((block) => {
                const group = block.group || '';
                if (!groups.has(group)) {
                    groups.set(group, new Map());
                }
                const rows = groups.get(group);
                // two blocks of the same name can be different things
                const key = JSON.stringify([block.trace, block.label]);
                if (!rows.has(key)) {
                    rows.set(key, { label: block.label, values: [] });
                }
                const values = rows.get(key).values;
                values[block.column] = (values[block.column] || 0) + block.value;
            });

            const table = create('table', 'pp-table');
            const line = (parent, tag, names, values) => {
                const row = parent.appendChild(create('tr'));
                names.forEach((name) => row.appendChild(create(tag, null, name)));
                values.forEach((value) => row.appendChild(create(tag, 'pp-number', value)));
            };
            const body = create('tbody');

            line(table.appendChild(create('thead')), 'th',
                hasGroups ? [this.labels.group, this.labels.name] : [this.labels.name], this.config.columns);
            table.appendChild(body);
            groups.forEach((rows, group) => rows.forEach((row) => {
                line(body, 'td', hasGroups ? [group, row.label] : [row.label], this.config.columns.map(
                    (_, column) => row.values[column] === undefined ? '' : this.write(row.values[column])
                ));
            }));
            line(table.appendChild(create('tfoot')), 'td',
                hasGroups ? [this.labels.total, ''] : [this.labels.total],
                this.config.columns.map((_, column) => this.write(this.totalOf(column))));

            this.tableBox.replaceChildren(table);
        }

        totalOf(column) {
            return this.config.blocks.reduce(
                (total, block) => block.column === column ? total + block.value : total, 0
            );
        }

        /* ------------------------------------------------------- diagram */

        draw() {
            this.leave();
            this.width = this.plot.clientWidth;
            if (!this.width) {
                // not visible: drawn as soon as it is
                return;
            }
            if (!window.d3 || !window.d3.sankey) {
                this.plot.replaceChildren(create('p', 'pp-notice pp-notice-error', this.labels.missingLibrary));
                return;
            }
            if (!this.config.blocks.length) {
                this.plot.replaceChildren(create('p', 'pp-muted', this.labels.empty));
                return;
            }

            const columns = this.config.columns;
            const fullest = window.ppSankeyLayout.mostBlocks(this.config);
            const height = this.config.height
                || Math.min(HIGHEST, Math.max(LOWEST, HEADER + GROUP_ROOM + fullest * ROOM_OF_A_BLOCK));
            const width = Math.max(this.width, LEFT + (columns.length - 1) * CLOSEST_COLUMNS + BLOCK_WIDTH + RIGHT);

            const area = {
                left: LEFT,
                right: width - RIGHT,
                top: HEADER + GROUP_ROOM - PADDING,
                bottom: height - 4,
                blockWidth: BLOCK_WIDTH,
                padding: PADDING,
            };
            // once for each diagram: it takes a moment, and the width of the page does not matter for it
            this.ordered = this.ordered
                || (this.config.fewestTurns ? window.ppSankeyOrder.withFewestTurns(this.config, area) : this.config);
            const layout = window.ppSankeyLayout.of(this.ordered, area);
            const svg = draw('svg', { width: width, height: height, role: 'img' });
            svg.setAttribute('aria-label', this.config.title || this.labels.value);

            this.fades = svg.appendChild(draw('defs', {}));
            this.fadeIds = new Map();
            this.drawn = [];

            layout.lines.forEach((heights) => {
                svg.appendChild(draw('path', { d: separator(heights, area, width), class: 'pp-sankey-line' }));
            });
            layout.bands.forEach((band) => this.drawBand(svg, band));
            layout.blocks.forEach((place, index) => this.drawBlock(svg, place, index));
            this.drawNames(svg, layout.blocks, area);
            this.drawHeader(svg, area);

            // how far it was scrolled stays; the first time it is at its end
            const scrolled = this.hasDiagram ? this.plot.scrollLeft : width;
            this.plot.replaceChildren(svg);
            this.plot.scrollLeft = scrolled;
            this.hasDiagram = true;
        }

        drawBand(svg, band) {
            const entry = this.config.bands[band.index];
            const path = draw('path', { d: outline(band), class: 'pp-sankey-band' });
            path.style.fill = band.isOpen ? 'url(#' + this.fadeOf(entry) + ')' : this.colorOf(entry);
            svg.appendChild(path);
            this.drawn.push({ node: path, entry: entry });
        }

        /** The id of the color that a band in the open has: from nothing to full, or the other way. */
        fadeOf(entry) {
            const isComing = entry.from === undefined || entry.from === null;
            const color = this.colorOf(entry);
            const key = color + isComing;

            if (!this.fadeIds.has(key)) {
                const id = this.uid + '-fade-' + this.fadeIds.size;
                const fade = this.fades.appendChild(draw('linearGradient', { id: id }));
                [0, 1].forEach((offset) => {
                    const stop = fade.appendChild(draw('stop', { offset: offset }));
                    stop.style.stopColor = color;
                    stop.style.stopOpacity = isComing ? offset : 1 - offset;
                });
                this.fadeIds.set(key, id);
            }
            return this.fadeIds.get(key);
        }

        drawBlock(svg, place, index) {
            const entry = this.ordered.blocks[index];
            const block = draw('rect', {
                x: place.left,
                y: place.top,
                width: place.right - place.left,
                // also one that is worth next to nothing is there
                height: Math.max(place.bottom - place.top, 1),
                rx: Math.min(2, (place.bottom - place.top) / 2),
                class: 'pp-sankey-block',
            });
            block.style.fill = this.colorOf(entry);
            svg.appendChild(block);
            this.drawn.push({ node: block, entry: entry });
        }

        /** The names of the groups, and those of the blocks: where something appears first, and in the last column. */
        drawNames(svg, places, area) {
            const columns = this.config.columns.length;
            const step = columns > 1 ? stepOf(area, columns) : RIGHT;
            const seen = new Set();

            this.ordered.blocks.forEach((entry, index) => {
                const place = places[index];
                const isLast = entry.column === columns - 1;
                const room = (isLast ? RIGHT : step - BLOCK_WIDTH) - 2 * NAME_GAP;

                if (entry.group && place.isFirstOfGroup) {
                    const name = draw('text', { x: place.left, y: place.top - 5, class: 'pp-sankey-group' });
                    svg.appendChild(name);
                    this.shorten(name, entry.group, room + BLOCK_WIDTH);
                }

                const key = JSON.stringify([entry.trace, entry.group, entry.label]);
                if ((isLast || !seen.has(key)) && place.bottom - place.top >= LOWEST_WITH_NAME) {
                    const name = draw('text', {
                        x: place.right + NAME_GAP,
                        y: (place.top + place.bottom) / 2,
                        class: 'pp-sankey-name',
                    });
                    svg.appendChild(name);
                    this.shorten(name, entry.label, room);
                    seen.add(key);
                }
            });
        }

        /** Writes a text, with "…" at its end if it has not enough room. */
        shorten(node, text, room) {
            if (!this.ruler) {
                this.ruler = document.createElement('canvas').getContext('2d');
            }
            const style = getComputedStyle(this.root);
            this.ruler.font = style.fontSize + ' ' + style.fontFamily;

            let shown = String(text);
            while (shown.length > 1 && this.ruler.measureText(shown).width * 0.9 > room) {
                shown = shown.replace(/\u2026$/, '').slice(0, -1).trimEnd() + '\u2026';
            }
            node.textContent = shown;
        }

        drawHeader(svg, area) {
            const count = this.config.columns.length;
            const step = stepOf(area, count);

            this.config.columns.forEach((name, column) => {
                const x = area.left + column * step + area.blockWidth / 2;
                svg.append(
                    draw('text', { x: x, y: 13, class: 'pp-sankey-column' }, name),
                    draw('text', { x: x, y: 29, class: 'pp-sankey-total' }, this.write(this.totalOf(column)))
                );
            });
        }

        /* ------------------------------------------------------- pointer */

        onPointer(event) {
            const found = (this.drawn || []).find((part) => part.node === event.target);
            if (!found) {
                this.leave();
                return;
            }

            if (found !== this.pointed) {
                this.pointed = found;
                this.trace(found);
                this.writeDetails(found.entry);
            }
            this.placeDetails(event);
        }

        leave() {
            this.pointed = null;
            this.hovered.hidden = true;
            this.plot.classList.remove('pp-sankey-tracing');
        }

        /** Brings out what belongs together; everything else steps back. */
        trace(pointed) {
            const trace = pointed.entry.trace;

            this.drawn.forEach((part) => {
                const isTraced = part === pointed || (trace !== undefined && part.entry.trace === trace);
                part.node.classList.toggle('pp-sankey-traced', isTraced);
                part.node.classList.toggle('pp-sankey-pointed', part === pointed);
            });
            this.plot.classList.add('pp-sankey-tracing');
        }

        writeDetails(entry) {
            const values = entry.value === undefined ? [entry.start, entry.end] : [entry.value];
            const details = entry.details || values.filter((value) => value !== undefined).map(
                (value) => [this.labels.value, this.write(value)]
            );

            this.hovered.replaceChildren(create('div', 'pp-sankey-hovered-title', entry.label || ''));
            details.forEach((pair) => {
                this.hovered.append(create('span', 'pp-muted', pair[0]), create('span', null, pair[1]));
            });
            this.hovered.hidden = false;
        }

        /** Beside the pointer, and never outside the window. */
        placeDetails(event) {
            const width = this.hovered.offsetWidth;
            const height = this.hovered.offsetHeight;
            const right = event.clientX + POINTER_GAP;
            const left = right + width > window.innerWidth - EDGE ? event.clientX - POINTER_GAP - width : right;
            const top = Math.min(event.clientY + POINTER_GAP, window.innerHeight - height - EDGE);

            this.hovered.style.left = Math.max(EDGE, left) + 'px';
            this.hovered.style.top = Math.max(EDGE, top) + 'px';
        }
    }

    customElements.define('pp-sankey', PpSankey);
})();
