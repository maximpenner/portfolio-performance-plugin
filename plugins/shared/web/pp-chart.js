/*
 * <pp-chart>: a line, bar, pie or doughnut chart.
 *
 * - hovering shows the values: of all series at that place for lines and
 *   bars, of the slice for pie and doughnut
 * - drawn when it becomes visible, so it can be inside a tab or a section
 *   that is closed at first
 * - the button below the chart shows the same figures as a table
 * - the colors are those of the palette in pp-elements.css; font and grid
 *   follow the theme of Portfolio Performance
 *
 * The element is filled from a JSON block inside it:
 *
 * <pp-chart>
 *   <script type="application/json">
 *   {
 *     "type": "line",
 *     "title": "Dividends per year",
 *     "categories": [ "2022", "2023", "2024" ],
 *     "series": [ { "label": "Dividends", "values": [ 120.5, 180, 210.25 ] } ],
 *     "xLabel": "Year",
 *     "yLabel": "Dividends",
 *     "unit": "EUR",
 *     "decimals": 2,
 *     "format": { "decimalSeparator": ".", "groupingSeparator": "," },
 *     "stacked": false,
 *     "filled": false,
 *     "height": 300,
 *     "marks": [ { "series": 0, "at": 1.5, "text": "Sold here" } ],
 *     "lines": [ { "from": { "at": 0, "value": 120.5 }, "to": { "at": 2, "value": 120.5 },
 *                  "text": "Two years", "arrow": "both" } ],
 *     "rightAxis": { "label": "Dividends", "unit": "USD", "decimals": 2 },
 *     "startAtZero": false,
 *     "labels": { "showTable": "Show as table" }
 *   }
 *   </script>
 * </pp-chart>
 *
 * Only "type", "categories" and "series" are needed. "xLabel" and "yLabel"
 * are written along the axes of a line or bar chart; the unit follows the
 * one of the values in brackets. A value that does not exist is null. All
 * texts are plain text, never HTML. "labels" replaces the English texts in
 * DEFAULT_LABELS.
 *
 * "marks" are points of a line chart that an arrow with a text points at.
 * "series" is the line and "at" the category, both counted from 0; 1.5 is
 * halfway between the second and the third one.
 *
 * "lines" are straight lines between two places of a line chart, each with a
 * text, for a distance that means something: how long, or how far down. A
 * place is a category, counted like "at" of a mark, and a value. "arrow" is
 * "end" for a head at "to", "both" for one at each end, and missing for none;
 * "dashed" makes a line of dashes, fainter than the others. A line belongs to
 * the series "series", the first one if not given: it is read off the axis of
 * that series, and hidden with it.
 *
 * "rightAxis" is a second axis of values, on the right side of a line chart,
 * for the series with "axis": "right". It has its own label, unit and
 * decimals, and reaches from the lowest to the highest value of its series,
 * with some room below and above.
 *
 * "startAtZero" makes the axes of values of a line chart, the left and the
 * right one, start exactly at zero. Only an axis with a negative value reaches
 * further down. Bars always start at zero.
 *
 * A script of the page can have other figures drawn: element.update(config),
 * with what the JSON block holds.
 *
 * Needs vendor/chart.js, pp-elements (script and style) and pp-chart.css.
 * Include this file at the end of <body>.
 */
(function () {
    'use strict';

    const DEFAULT_LABELS = {
        showTable: 'Show as table',
        showChart: 'Show as chart',
        category: '',
        other: 'Other',
        share: 'Share',
        tooManySeries: 'Only the first {count} series are shown.',
        missingLibrary: 'The chart cannot be shown: Chart.js is not part of this page.',
    };

    const TYPES = ['line', 'bar', 'pie', 'doughnut'];
    const ROUND = ['pie', 'doughnut'];
    const TAB_SHOWN = 'pp-tab-shown';

    /*
     * The colors of the series, in this order and never repeated: more
     * series than colors are not drawn, more slices are added up as "Other".
     * The order keeps neighbors apart for readers with a color vision
     * deficiency.
     */
    const SERIES = ['blue', 'orange', 'purple', 'green', 'pink', 'yellow', 'teal', 'red'];

    const DEFAULT_HEIGHT = 300;
    const MAX_BAR = 24;
    /** with more points than this, a line is drawn without markers */
    const MAX_MARKERS = 24;

    // of a mark, in pixels
    const MARK_RADIUS = 5;
    const MARK_PADDING = 4;
    /** how far the text of a mark may be above or below its point, the first that fits is taken */
    const MARK_DISTANCES = [22, 44, 70, 100];
    /** the same to the side of it */
    const MARK_SIDES = [0, 14];
    /** a text this close to a line covers it */
    const TEXT_GAP = 2;
    const ARROW_HEAD = 7;

    /** between a line of "lines" and its text, in pixels */
    const LINE_GAP = 5;
    /** where along such a line its text can stand, the first that fits is taken */
    const LINE_PLACES = [0.5, 0.25, 0.75, 0, 1];
    const DASHES = [4, 4];

    /** below the lowest and above the highest value of the right axis, as a part of what is between them */
    const RIGHT_MARGIN = 0.05;
    const MOST_DECIMALS = 8;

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

    // ---------------------------------------------------------------- theme

    /** "rgb(48, 46, 48)" as [48, 46, 48] */
    function channels(color) {
        const parts = (color.match(/[\d.]+/g) || []).slice(0, 3).map(Number);
        return parts.length === 3 ? parts : [0, 0, 0];
    }

    function rgb(parts, alpha) {
        const rounded = parts.map(Math.round).join(', ');
        return alpha === undefined ? 'rgb(' + rounded + ')' : 'rgba(' + rounded + ', ' + alpha + ')';
    }

    /** a color between two others; a canvas cannot use the color-mix() of the style sheet */
    function mix(first, second, shareOfFirst) {
        return first.map((value, index) => value * shareOfFirst + second[index] * (1 - shareOfFirst));
    }

    /**
     * The colors and the font of the page, read where the element is.
     *
     * @param {Array<string>} own - the colors the series of the chart ask for
     */
    function themeOf(host, own) {
        const probe = create('span', 'pp-chart-probe');
        host.appendChild(probe);

        function resolved(property, value) {
            probe.style[property] = value;
            return channels(getComputedStyle(probe)[property]);
        }

        const background = resolved('backgroundColor', 'var(--ppe-background, #ffffff)');
        const foreground = resolved('color', 'var(--ppe-foreground, #000000)');
        const muted = resolved('color', 'var(--ppe-muted, #707070)');
        const colors = {};
        SERIES.concat(own).forEach((name) => {
            const color = window.ppColor(name);
            if (color) {
                colors[name] = rgb(resolved('color', color));
            }
        });
        const style = getComputedStyle(host);

        probe.remove();

        return {
            surface: rgb(background),
            text: rgb(foreground),
            muted: rgb(muted),
            grid: rgb(mix(foreground, background, 0.1)),
            axis: rgb(mix(foreground, background, 0.3)),
            tooltip: rgb(mix(foreground, background, 0.9)),
            // by the name or the "#rrggbb" a series gives
            colors: colors,
            series: SERIES.map((name) => colors[name]),
            fontFamily: style.fontFamily,
            fontSize: parseFloat(style.fontSize) || 14,
        };
    }

    // -------------------------------------------------------------- numbers

    /**
     * @param {object} [format] - the separators
     * @param {{unit: string, decimals: number}} axis - whose figures are written
     */
    function formatterOf(format, axis) {
        format = format || {};
        const decimalSeparator = format.decimalSeparator || '.';
        const groupingSeparator = format.groupingSeparator === undefined ? ',' : format.groupingSeparator;
        const decimals = Number.isInteger(axis.decimals) ? axis.decimals : 2;

        function number(value, places) {
            const parts = Math.abs(value).toFixed(places).split('.');
            const whole = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, groupingSeparator);
            const sign = value < 0 && Number(Math.abs(value).toFixed(places)) !== 0 ? '-' : '';
            return sign + whole + (parts[1] ? decimalSeparator + parts[1] : '');
        }

        /** the decimals of the marks of an axis: more than usual if they are too close together for that */
        function placesFor(marks) {
            const step = marks.length > 1 ? Math.abs(marks[1] - marks[0]) : 0;
            let places = Math.min(decimals, 2);
            while (places < MOST_DECIMALS && marks.some((mark) =>
                Math.abs(Number(mark.toFixed(places)) - mark) > step / 100)) {
                places++;
            }
            return places;
        }

        return {
            /** a figure of the data, with the unit */
            value: function (value) {
                if (value === null || value === undefined) {
                    return '';
                }
                return number(value, decimals) + (axis.unit ? ' ' + axis.unit : '');
            },

            /** a figure of the data for a column of a table */
            plain: function (value) {
                return value === null || value === undefined ? '' : number(value, decimals);
            },

            percent: function (fraction) {
                return number(fraction * 100, 1) + ' %';
            },

            /**
             * A mark of the axis: short, and of one kind along the whole axis.
             *
             * @param {number} largest - the largest figure of the axis, without its sign
             * @param {Array<number>} marks - the figures of all marks of the axis
             */
            tick: function (value, largest, marks) {
                const unit = largest >= 1e6 ? 1e6 : largest >= 1e4 ? 1e3 : null;

                // a short form has one decimal; marks closer together would read the same
                const isShort = unit !== null && marks.every(function (mark) {
                    return mark % (unit / 10) === 0;
                });

                if (isShort) {
                    return number(value / unit, value % unit === 0 ? 0 : 1) + (unit === 1e6 ? 'M' : 'K');
                }
                return number(value, Number.isInteger(value) ? 0 : placesFor(marks));
            },
        };
    }

    // ----------------------------------------------------------------- data

    function numbers(values, length) {
        const result = [];
        for (let index = 0; index < length; index++) {
            const value = (values || [])[index];
            result.push(typeof value === 'number' && isFinite(value) ? value : null);
        }
        return result;
    }

    /**
     * What is drawn: the categories and the series, cut down to what the
     * colors allow.
     */
    function dataOf(config, labels, theme) {
        const colors = theme.series;
        const isRound = ROUND.includes(config.type);
        const hasRightAxis = config.type === 'line' && Boolean(config.rightAxis);
        let categories = (config.categories || []).map(String);
        let series = (config.series || []).map((entry) => ({
            label: String(entry.label === undefined ? '' : entry.label),
            values: numbers(entry.values, categories.length),
            color: theme.colors[entry.color],
            isRight: hasRightAxis && entry.axis === 'right',
        }));
        let note = '';

        if (isRound) {
            // one whole: the first series, and at most as many slices as there are colors
            series = series.slice(0, 1);

            if (series.length && categories.length > colors.length) {
                const kept = colors.length - 1;
                const rest = series[0].values.slice(kept).reduce((sum, value) => sum + (value || 0), 0);
                categories = categories.slice(0, kept).concat(labels.other);
                series[0].values = series[0].values.slice(0, kept).concat(rest);
            }
        } else if (series.length > colors.length) {
            series = series.slice(0, colors.length);
            note = labels.tooManySeries.replace('{count}', colors.length);
        }

        series.forEach((entry, index) => {
            entry.color = entry.color || colors[index];
        });

        return { categories: categories, series: series, note: note, isRound: isRound };
    }

    /**
     * How far the right axis reaches.
     *
     * @param {Array<object>} series - those of the right axis
     * @param {boolean} startAtZero - from zero on, or below it if there is a negative value
     * @returns {{min: number, max: number}|null} null if they have no value
     */
    function rangeOf(series, startAtZero) {
        let lowest = Infinity;
        let highest = -Infinity;
        series.forEach((entry) => entry.values.filter((value) => value !== null).forEach((value) => {
            lowest = Math.min(lowest, value);
            highest = Math.max(highest, value);
        }));
        if (lowest > highest) {
            return null;
        }
        if (startAtZero) {
            lowest = Math.min(lowest, 0);
            highest = Math.max(highest, 0);
        }

        // a level line has nothing between its lowest and its highest value
        const margin = (highest - lowest || Math.abs(highest) || 1) * RIGHT_MARGIN;
        return { min: startAtZero && lowest === 0 ? 0 : lowest - margin, max: highest + margin };
    }

    // ---------------------------------------------------------------- chart

    /** A vertical hairline at the place the pointer is at, for line charts. */
    function crosshair(theme) {
        return {
            id: 'ppCrosshair',
            afterDatasetsDraw: function (chart) {
                const active = chart.getActiveElements();
                if (!active.length) {
                    return;
                }

                const context = chart.ctx;
                const x = Math.round(active[0].element.x) + 0.5;

                context.save();
                context.strokeStyle = theme.axis;
                context.lineWidth = 1;
                context.beginPath();
                context.moveTo(x, chart.chartArea.top);
                context.lineTo(x, chart.chartArea.bottom);
                context.stroke();
                context.restore();
            },
        };
    }

    /**
     * The points of a line that is drawn: one for each category, null where it has no value.
     *
     * @returns {Array<{x: number, y: number}|null>} empty if the line was hidden with the legend
     */
    function pointsOf(chart, series) {
        if (!chart.data.datasets[series] || !chart.isDatasetVisible(series)) {
            return [];
        }
        return chart.getDatasetMeta(series).data.map((point) => (point.skip ? null : { x: point.x, y: point.y }));
    }

    /** The place on a line between two of its points; null if the line is not drawn there. */
    function placeOn(points, at) {
        const before = points[Math.floor(at)];
        const after = points[Math.ceil(at)];
        if (!before || !after) {
            return null;
        }

        const part = at - Math.floor(at);
        return { x: before.x + (after.x - before.x) * part, y: before.y + (after.y - before.y) * part };
    }

    /** Points along the lines, close enough together that no text fits between them. */
    function tracesOf(lines) {
        const traces = [];
        lines.forEach((points) => {
            points.forEach((point, index) => {
                const next = points[index + 1];
                if (!point || !next) {
                    return;
                }
                const steps = Math.ceil(Math.max(Math.abs(next.x - point.x), Math.abs(next.y - point.y)) / 6) || 1;
                for (let step = 0; step <= steps; step++) {
                    traces.push(placeOn([point, next], step / steps));
                }
            });
        });
        return traces;
    }

    /**
     * Where the text of a mark can stand: above or below its point, to the
     * left or to the right of it, near before far. A line that runs straight
     * up or down through the point leaves room only at some distance to the side.
     *
     * @param {{x: number, y: number}} place - the point of the mark
     * @param {{width: number, height: number}} size - of the text
     * @returns {Array<{left: number, top: number}>}
     */
    function cornersAtPoint(place, size) {
        return MARK_DISTANCES.flatMap((distance) => MARK_SIDES.flatMap((side) =>
            [place.y - distance - size.height, place.y + distance].flatMap((top) =>
                [place.x - side - size.width, place.x + side].map((left) => ({ left: left, top: top })))));
    }

    /** The same for the text of a line: above, below, to the right or to the left of it. */
    function cornersAtLine(from, to, size) {
        return LINE_PLACES.flatMap((part) => {
            const place = placeOn([from, to], part);
            return [
                { left: place.x - size.width / 2, top: place.y - LINE_GAP - size.height },
                { left: place.x - size.width / 2, top: place.y + LINE_GAP },
                { left: place.x + LINE_GAP, top: place.y - size.height / 2 },
                { left: place.x - LINE_GAP - size.width, top: place.y - size.height / 2 },
            ];
        });
    }

    /**
     * Where a text covers the least.
     *
     * @param {Array<{left: number, top: number}>} corners - where it can stand, the best place first
     * @param {{width: number, height: number}} size - of the text
     * @param {object} area - of the chart
     * @param {Array<{x: number, y: number}>} traces - what the text should not cover
     * @param {Array<object>} taken - the boxes of other texts, which it must not cover
     * @returns {{left: number, top: number, right: number, bottom: number, cost: number}} the cost is 0
     *          if it covers nothing
     */
    function boxFor(corners, size, area, traces, taken) {
        let best = null;

        corners.forEach((corner) => {
            const left = Math.max(area.left, Math.min(corner.left, area.right - size.width));
            const box = { left: left, top: corner.top, right: left + size.width, bottom: corner.top + size.height };

            const isOutside = box.top < area.top || box.bottom > area.bottom;
            const isTaken = taken.some((other) => box.left < other.right && other.left < box.right
                && box.top < other.bottom && other.top < box.bottom);
            const covered = traces.filter((trace) => trace.x > box.left - TEXT_GAP && trace.x < box.right + TEXT_GAP
                && trace.y > box.top - TEXT_GAP && trace.y < box.bottom + TEXT_GAP).length;

            box.cost = (isOutside || isTaken ? traces.length + 1 : 0) + covered;
            if (best === null || box.cost < best.cost) {
                best = box;
            }
        });

        return best;
    }

    /**
     * What is written into a line chart: the points an arrow with a text
     * points at, and the lines between two places. They are drawn together, so
     * that no text covers another one.
     */
    function notes(marks, lines, theme) {
        /** The head of an arrow at one end of a line, drawn into the present path. */
        function addHead(context, from, to) {
            const angle = Math.atan2(to.y - from.y, to.x - from.x);
            [-0.5, 0.5].forEach((turn) => {
                context.moveTo(to.x, to.y);
                context.lineTo(
                    to.x - Math.cos(angle + turn) * ARROW_HEAD,
                    to.y - Math.sin(angle + turn) * ARROW_HEAD
                );
            });
        }

        function drawLine(context, line) {
            // there is no room for a head on a line that is hardly longer
            const hasRoom = Math.hypot(line.to.x - line.from.x, line.to.y - line.from.y) > 2 * ARROW_HEAD;

            context.strokeStyle = line.isDashed ? theme.muted : theme.text;
            context.lineWidth = line.isDashed ? 1 : 1.5;
            context.setLineDash(line.isDashed ? DASHES : []);
            context.beginPath();
            context.moveTo(line.from.x, line.from.y);
            context.lineTo(line.to.x, line.to.y);
            if (hasRoom && (line.arrow === 'end' || line.arrow === 'both')) {
                addHead(context, line.from, line.to);
            }
            if (hasRoom && line.arrow === 'both') {
                addHead(context, line.to, line.from);
            }
            context.stroke();
            context.setLineDash([]);
        }

        /** No line of the grid runs through the text. */
        function drawText(context, text, box) {
            context.fillStyle = theme.surface;
            context.fillRect(box.left, box.top, box.right - box.left, box.bottom - box.top);
            context.fillStyle = theme.text;
            context.fillText(text, box.left + MARK_PADDING, (box.top + box.bottom) / 2);
        }

        function drawArrow(context, box, place) {
            const from = {
                x: Math.max(box.left + MARK_PADDING, Math.min(place.x, box.right - MARK_PADDING)),
                y: box.bottom < place.y ? box.bottom : box.top,
            };
            const angle = Math.atan2(place.y - from.y, place.x - from.x);
            // it ends just before the point
            const to = {
                x: place.x - Math.cos(angle) * (MARK_RADIUS + 3),
                y: place.y - Math.sin(angle) * (MARK_RADIUS + 3),
            };

            context.strokeStyle = theme.text;
            context.lineWidth = 1.5;
            context.beginPath();
            context.moveTo(from.x, from.y);
            context.lineTo(to.x, to.y);
            addHead(context, from, to);
            context.stroke();
        }

        /** The lines whose series is shown, with their ends in pixels. */
        function linesIn(chart) {
            return lines.filter((line) => chart.data.datasets[line.series || 0]
                && chart.isDatasetVisible(line.series || 0)).map((line) => {
                const values = chart.scales[chart.data.datasets[line.series || 0].yAxisID];
                const placeOf = (end) => ({
                    x: chart.scales.x.getPixelForValue(end.at),
                    y: values.getPixelForValue(end.value),
                });
                return {
                    from: placeOf(line.from),
                    to: placeOf(line.to),
                    text: line.text ? String(line.text) : '',
                    arrow: line.arrow,
                    isDashed: Boolean(line.dashed),
                };
            });
        }

        return {
            id: 'ppNotes',
            afterDatasetsDraw: function (chart) {
                if (!marks.length && !lines.length) {
                    return;
                }

                const context = chart.ctx;
                const drawn = chart.data.datasets.map((_, index) => pointsOf(chart, index));
                const shown = marks
                    .map((entry) => ({ text: String(entry.text), place: placeOn(drawn[entry.series] || [], entry.at) }))
                    .filter((mark) => mark.place !== null);
                const between = linesIn(chart);

                const traces = tracesOf(drawn.concat(between.map((line) => [line.from, line.to])));
                const taken = shown.map((mark) => ({
                    left: mark.place.x - MARK_RADIUS,
                    top: mark.place.y - MARK_RADIUS,
                    right: mark.place.x + MARK_RADIUS,
                    bottom: mark.place.y + MARK_RADIUS,
                }));

                context.save();
                context.font = window.Chart.defaults.font.size + 'px ' + theme.fontFamily;
                context.textBaseline = 'middle';
                context.lineCap = 'round';

                function sizeOf(text) {
                    return {
                        width: context.measureText(text).width + 2 * MARK_PADDING,
                        height: window.Chart.defaults.font.size + 2 * MARK_PADDING,
                    };
                }

                function boxAt(corners, size) {
                    return boxFor(corners, size, chart.chartArea, traces, taken);
                }

                /** A text with an arrow that points at a place. */
                function pointAt(place, text, box) {
                    taken.push(box);
                    drawText(context, text, box);
                    drawArrow(context, box, place);
                }

                between.forEach((line) => drawLine(context, line));
                // first, as a text next to a line has fewer places than one with an arrow of its own
                between.filter((line) => line.text).forEach((line) => {
                    const size = sizeOf(line.text);
                    const middle = placeOn([line.from, line.to], 0.5);
                    const near = boxAt(cornersAtLine(line.from, line.to, size), size);
                    const apart = near.cost > 0 ? boxAt(cornersAtPoint(middle, size), size) : near;

                    if (apart.cost < near.cost) {
                        pointAt(middle, line.text, apart);
                    } else {
                        taken.push(near);
                        drawText(context, line.text, near);
                    }
                });

                shown.forEach((mark) => {
                    const size = sizeOf(mark.text);
                    pointAt(mark.place, mark.text, boxAt(cornersAtPoint(mark.place, size), size));

                    // a ring in the color of the page keeps the point apart from its line
                    context.strokeStyle = theme.surface;
                    context.lineWidth = 2;
                    context.fillStyle = theme.text;
                    context.beginPath();
                    context.arc(mark.place.x, mark.place.y, MARK_RADIUS, 0, 2 * Math.PI);
                    context.fill();
                    context.stroke();
                });
                context.restore();
            },
        };
    }

    /**
     * What an axis shows, written along it.
     *
     * @param {string} [label]
     * @param {string} [unit] - of the figures along the axis; follows the label in brackets
     */
    function axisTitle(label, unit, theme) {
        const name = label ? String(label) : '';
        const text = name && unit ? name + ' (' + unit + ')' : name || (unit ? String(unit) : '');

        return { display: text !== '', text: text, color: theme.muted };
    }

    function datasetsOf(config, data, theme) {
        // under the mouse the library would make every color stronger: it is given the same one again
        if (data.isRound) {
            const colors = data.categories.map((_, index) => theme.series[index]);

            return data.series.map((entry) => ({
                label: entry.label,
                data: entry.values,
                backgroundColor: colors,
                hoverBackgroundColor: colors,
                // a gap in the color of the page keeps the slices apart
                borderColor: theme.surface,
                borderWidth: 2,
                hoverOffset: 4,
            }));
        }

        if (config.type === 'bar') {
            return data.series.map((entry) => ({
                label: entry.label,
                data: entry.values,
                backgroundColor: entry.color,
                hoverBackgroundColor: entry.color,
                maxBarThickness: MAX_BAR,
                // the bars of one category stand together, with air to the next category
                categoryPercentage: 0.6,
                // rounded where the value ends, square at the baseline
                borderRadius: config.stacked ? 0 : 4,
                borderSkipped: 'start',
                // stacked parts are kept apart by a gap in the color of the page
                borderColor: theme.surface,
                borderWidth: config.stacked ? 2 : 0,
            }));
        }

        const hasMarkers = data.categories.length <= MAX_MARKERS;

        return data.series.map((entry) => ({
            label: entry.label,
            data: entry.values,
            yAxisID: entry.isRight ? 'right' : 'y',
            borderColor: entry.color,
            borderWidth: 2,
            borderJoinStyle: 'round',
            borderCapStyle: 'round',
            // a wash below the line, never a block of color
            backgroundColor: rgb(channels(entry.color), 0.1),
            fill: config.filled ? 'origin' : false,
            pointRadius: hasMarkers ? 4 : 0,
            pointHoverRadius: 5,
            pointBackgroundColor: entry.color,
            pointHoverBackgroundColor: entry.color,
            // a ring in the color of the page keeps a marker readable on a line
            pointBorderColor: theme.surface,
            pointBorderWidth: 2,
            pointHoverBorderColor: theme.surface,
            pointHoverBorderWidth: 2,
            spanGaps: false,
        }));
    }

    /**
     * An axis of values.
     *
     * @param {string} [label] - what its figures are
     * @param {string} [unit] - of its figures
     */
    function valueAxis(label, unit, theme, format) {
        return {
            title: axisTitle(label, unit, theme),
            grid: { color: theme.grid, lineWidth: 1 },
            border: { display: false },
            ticks: {
                color: theme.muted,
                callback: function (value, index, marks) {
                    return format.tick(
                        value,
                        Math.max(Math.abs(this.max), Math.abs(this.min)),
                        marks.map((mark) => mark.value)
                    );
                },
            },
        };
    }

    /**
     * @param {{left: object, right: object}} formats - of the figures of the two axes
     */
    function optionsOf(config, data, theme, formats) {
        const total = data.isRound && data.series.length
            ? data.series[0].values.reduce((sum, value) => sum + (value || 0), 0)
            : 0;

        const isLine = config.type === 'line';
        const hasNotes = isLine && Boolean((config.marks || []).length || (config.lines || []).length);
        const key = isLine ? 'line' : 'rectRounded';

        const options = {
            // room for the dot of a mark at the last category
            layout: { padding: { right: hasNotes ? MARK_RADIUS + 1 : 0 } },
            responsive: true,
            maintainAspectRatio: false,
            // a page that is opened again and again should not move each time
            animation: false,
            interaction: data.isRound ? { mode: 'nearest', intersect: true } : { mode: 'index', intersect: false },
            plugins: {
                legend: {
                    // a single series is named by the title, a pie by its slices
                    display: data.isRound || data.series.length > 1,
                    position: data.isRound ? 'right' : 'top',
                    align: data.isRound ? 'center' : 'start',
                    labels: {
                        color: theme.text,
                        usePointStyle: true,
                        boxWidth: 18,
                        boxHeight: 8,
                        padding: 14,
                    },
                },
                tooltip: {
                    backgroundColor: theme.tooltip,
                    titleColor: theme.surface,
                    bodyColor: theme.surface,
                    usePointStyle: true,
                    boxPadding: 4,
                    padding: 8,
                    cornerRadius: 4,
                    callbacks: {
                        // the key of a row is the color of its series, not the ring of its marker
                        labelColor: function (item) {
                            const color = data.isRound
                                ? theme.series[item.dataIndex]
                                : data.series[item.datasetIndex].color;
                            return { borderColor: color, backgroundColor: color, borderWidth: isLine ? 2 : 0 };
                        },
                        labelPointStyle: function () {
                            return { pointStyle: key, rotation: 0 };
                        },
                        label: function (item) {
                            const format = data.series[item.datasetIndex].isRight ? formats.right : formats.left;
                            const value = data.isRound ? item.parsed : item.parsed.y;
                            const name = data.isRound ? item.label : item.dataset.label;
                            const share = data.isRound && total > 0 ? ' (' + format.percent(value / total) + ')' : '';
                            return ' ' + format.value(value) + share + (name ? '  ' + name : '');
                        },
                    },
                },
            },
        };

        if (data.isRound) {
            if (config.type === 'doughnut') {
                options.cutout = '62%';
            }
            return options;
        }

        // a line is keyed by a short stroke, a bar by a box; both in the color of the series
        options.plugins.legend.labels.generateLabels = function (chart) {
            return data.series.map((entry, index) => ({
                text: entry.label,
                datasetIndex: index,
                hidden: !chart.isDatasetVisible(index),
                fontColor: theme.text,
                fillStyle: entry.color,
                strokeStyle: entry.color,
                lineWidth: isLine ? 2 : 0,
                pointStyle: key,
            }));
        };

        options.scales = {
            x: {
                stacked: config.type === 'bar' && Boolean(config.stacked),
                title: axisTitle(config.xLabel, null, theme),
                grid: { display: false },
                border: { color: theme.axis },
                ticks: { color: theme.muted, maxRotation: 0, autoSkipPadding: 12 },
            },
            y: Object.assign(valueAxis(config.yLabel, config.unit, theme, formats.left), {
                stacked: config.type === 'bar' && Boolean(config.stacked),
                // the length of a bar is its value, so bars start at zero
                beginAtZero: config.type === 'bar' || Boolean(config.startAtZero),
            }),
        };

        const onRight = data.series.filter((entry) => entry.isRight);
        if (onRight.length) {
            const range = rangeOf(onRight, Boolean(config.startAtZero));
            const right = valueAxis(config.rightAxis.label, config.rightAxis.unit, theme, formats.right);
            // no mark at the two ends, which are no round figures
            right.ticks.includeBounds = false;

            // an axis is hidden together with its lines
            options.scales.y.display = 'auto';
            options.scales.right = Object.assign(right, range, {
                axis: 'y',
                position: 'right',
                display: range === null ? false : 'auto',
                // one grid, that of the left axis
                grid: { display: false },
                // the library ends an axis at its first and its last mark, which would cut off the lines
                afterBuildTicks: function (axis) {
                    Object.assign(axis, range);
                },
            });
        }

        return options;
    }

    // ---------------------------------------------------------------- table

    /**
     * @param {{left: object, right: object}} formats - of the figures of the two axes
     */
    function tableOf(data, formats, labels) {
        const table = create('table', 'pp-table');
        const head = table.appendChild(create('thead')).appendChild(create('tr'));
        const body = table.appendChild(create('tbody'));

        const total = data.isRound && data.series.length
            ? data.series[0].values.reduce((sum, value) => sum + (value || 0), 0)
            : 0;

        head.appendChild(create('th', '', labels.category));
        data.series.forEach((entry) => head.appendChild(create('th', 'pp-number', entry.label)));
        if (data.isRound) {
            head.appendChild(create('th', 'pp-number', labels.share));
        }

        data.categories.forEach((category, index) => {
            const row = body.appendChild(create('tr'));
            row.appendChild(create('td', '', category));
            data.series.forEach((entry) => {
                const format = entry.isRight ? formats.right : formats.left;
                row.appendChild(create('td', 'pp-number', format.plain(entry.values[index])));
            });
            if (data.isRound) {
                const value = data.series[0].values[index];
                const share = total > 0 && value !== null ? formats.left.percent(value / total) : '';
                row.appendChild(create('td', 'pp-number', share));
            }
        });

        return table;
    }

    // -------------------------------------------------------------- element

    class PpChart extends HTMLElement {
        connectedCallback() {
            if (this.plot) {
                return;
            }

            const source = this.querySelector('[type="application/json"]');
            let config;
            try {
                config = JSON.parse(source ? source.textContent : '{}');
            } catch (error) {
                config = {};
            }

            this.config = config;
            this.labels = Object.assign({}, DEFAULT_LABELS, config.labels || {});
            // the table names its first column like the axis it replaces
            if (!this.labels.category && config.xLabel) {
                this.labels.category = String(config.xLabel);
            }

            if (!TYPES.includes(config.type)) {
                config.type = 'line';
            }

            if (config.title) {
                this.appendChild(create('div', 'pp-chart-title', config.title));
            }

            if (typeof window.Chart !== 'function') {
                this.appendChild(create('div', 'pp-notice pp-notice-error', this.labels.missingLibrary));
                this.plot = this.lastChild;
                return;
            }

            this.plot = this.appendChild(create('div', 'pp-chart-plot'));
            this.plot.style.height = (Number(config.height) > 0 ? Number(config.height) : DEFAULT_HEIGHT) + 'px';

            this.canvas = this.plot.appendChild(create('canvas'));
            this.canvas.setAttribute('role', 'img');
            const spoken = [config.title]
                .concat((config.marks || []).concat(config.lines || []).map((note) => note.text))
                .filter(Boolean);
            if (spoken.length) {
                this.canvas.setAttribute('aria-label', spoken.join('. '));
            }

            const bar = this.appendChild(create('div', 'pp-chart-bar'));
            this.toggle = bar.appendChild(create('button', 'pp-button', this.labels.showTable));
            this.toggle.type = 'button';
            this.toggle.addEventListener('click', () => this.showTable(Boolean(this.table) && this.table.hidden));
            this.note = bar.appendChild(create('span', 'pp-chart-note'));

            // inside a tab that is not shown or a section that is closed, the
            // element has no size and no colors to read yet
            if (this.offsetWidth > 0) {
                this.draw();
            } else {
                this.drawWhenShown();
            }
        }

        drawWhenShown() {
            if (typeof ResizeObserver === 'function') {
                // whatever hides the element: it gets a size when it is shown
                const observer = new ResizeObserver(() => {
                    if (this.offsetWidth > 0) {
                        this.stopWaiting();
                        this.draw();
                    }
                });
                observer.observe(this);
                this.stopWaiting = () => observer.disconnect();
                return;
            }

            // a browser without it: at least the tabs say when they show something
            const onShown = (event) => {
                if (event.target.contains(this) && this.offsetWidth > 0) {
                    this.stopWaiting();
                    this.draw();
                }
            };
            document.addEventListener(TAB_SHOWN, onShown);
            this.stopWaiting = () => document.removeEventListener(TAB_SHOWN, onShown);
        }

        /**
         * Draws other figures in place of the present ones, for a script of
         * the page whose figures follow what is entered. The view chosen
         * with the button, drawing or table, stays.
         *
         * @param {object} config - what the JSON block holds
         */
        update(config) {
            const isTable = Boolean(this.table) && !this.table.hidden;

            // not drawn yet because not shown yet: only the new figures are drawn
            if (this.stopWaiting) {
                this.stopWaiting();
                this.stopWaiting = null;
            }
            if (this.chart) {
                this.chart.destroy();
                this.chart = null;
            }

            let source = this.querySelector('[type="application/json"]');
            Array.from(this.children).forEach((child) => {
                if (child !== source) {
                    child.remove();
                }
            });
            if (!source) {
                // a script cannot make a <script>
                source = this.appendChild(create('template'));
                source.setAttribute('type', 'application/json');
            }
            source.textContent = JSON.stringify(config);

            this.plot = null;
            this.table = null;
            this.connectedCallback();

            if (isTable) {
                this.showTable(true);
            }
        }

        draw() {
            const config = this.config;
            const theme = themeOf(this, (config.series || []).map((entry) => entry.color));
            const formats = {
                left: formatterOf(config.format, config),
                right: formatterOf(config.format, config.rightAxis || {}),
            };
            const data = dataOf(config, this.labels, theme);

            this.note.textContent = data.note;

            this.table = this.insertBefore(tableOf(data, formats, this.labels), this.toggle.parentNode);
            this.table.hidden = true;

            const defaults = window.Chart.defaults;
            defaults.font.family = theme.fontFamily;
            defaults.font.size = Math.round(theme.fontSize * 0.9);
            defaults.color = theme.text;

            this.chart = new window.Chart(this.canvas, {
                type: config.type,
                data: { labels: data.categories, datasets: datasetsOf(config, data, theme) },
                options: optionsOf(config, data, theme, formats),
                plugins: config.type === 'line'
                    ? [crosshair(theme), notes(config.marks || [], config.lines || [], theme)]
                    : [],
            });
        }

        showTable(isShown) {
            if (!this.table) {
                return;
            }

            this.table.hidden = !isShown;
            this.plot.hidden = isShown;
            this.toggle.textContent = isShown ? this.labels.showChart : this.labels.showTable;
        }
    }

    customElements.define('pp-chart', PpChart);
})();
