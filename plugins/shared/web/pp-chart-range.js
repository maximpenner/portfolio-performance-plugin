/*
 * The part of a chart that <pp-chart> shows after zooming in, and how wide its
 * bars are then. Nothing here knows the page.
 *
 * A range is a part of the categories, { from: 2, to: 5 }: counted from 0, and
 * both belong to it. null stands for all of them.
 */
window.ppChartRange = (function () {
    'use strict';

    /** a line that ends at the edge is not cut off there because of a rounded figure, in pixels */
    const TOLERANCE = 0.5;

    /** the part of the room of a category that its bars take, as long as they are wide enough to be seen well */
    const BARS = 0.6;
    /** a bar narrower than this takes some of the air to the next category, in pixels */
    const WELL_SEEN = 8;
    /** the air that is left between two categories, in pixels; with less than four for each, a quarter of the room */
    const LEAST_AIR = 1;

    /** The values of the categories that are shown. */
    function shown(values, range) {
        return range ? values.slice(range.from, range.to + 1) : values;
    }

    /**
     * The part of a straight line that is inside an area.
     *
     * @param {{x: number, y: number}} from
     * @param {{x: number, y: number}} to
     * @param {{left: number, top: number, right: number, bottom: number}} area
     * @returns {{from: object, to: object, isFromCut: boolean, isToCut: boolean}|null} null if all of it is
     *          outside; an end is cut if the line goes on beyond it
     */
    function inside(from, to, area) {
        const across = to.x - from.x;
        const down = to.y - from.y;
        // as parts of the line: 0 is "from", 1 is "to"
        let start = 0;
        let end = 1;

        const isOutside = [
            [-across, from.x - area.left + TOLERANCE],
            [across, area.right + TOLERANCE - from.x],
            [-down, from.y - area.top + TOLERANCE],
            [down, area.bottom + TOLERANCE - from.y],
        ].some(function (edge) {
            const towards = edge[0];
            const distance = edge[1];
            if (towards === 0) {
                return distance < 0;
            }
            if (towards < 0) {
                start = Math.max(start, distance / towards);
            } else {
                end = Math.min(end, distance / towards);
            }
            return start > end;
        });

        function placeAt(part) {
            return { x: from.x + across * part, y: from.y + down * part };
        }

        return isOutside ? null : {
            from: placeAt(start),
            to: placeAt(end),
            isFromCut: start > 0,
            isToCut: end < 1,
        };
    }

    /**
     * The part of the room of a category that its bars take.
     *
     * @param {number} room - of one category, in pixels
     * @param {number} bars - so many stand side by side
     */
    function barsIn(room, bars) {
        const most = Math.max(1 - LEAST_AIR / room, 0.75);

        return Math.min(Math.max(BARS, bars * WELL_SEEN / room), most);
    }

    /**
     * Whether a category has two bars on top of each other, when the bars of all series are stacked: one above zero
     * and one below it stand on different sides.
     *
     * @param {Array<Array<number|null>>} series - the values of each
     */
    function isPiled(series) {
        return (series[0] || []).some(function (_, place) {
            const signs = series.map(function (values) {
                return Math.sign(values[place] || 0);
            }).filter(Boolean);
            return new Set(signs).size < signs.length;
        });
    }

    return { shown: shown, inside: inside, barsIn: barsIn, isPiled: isPiled };
})();
