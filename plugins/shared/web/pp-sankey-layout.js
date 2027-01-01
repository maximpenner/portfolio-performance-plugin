/*
 * Where the blocks and the bands of <pp-sankey> are, in pixels. Nothing of a
 * page is used here, so it can run outside of one.
 *
 *   window.ppSankeyLayout.of(data, area)
 *
 * - "data": the columns, blocks and bands as <pp-sankey> reads them, see
 *   pp-sankey.js
 * - "area": { left, right, top, bottom, blockWidth, padding }. The first
 *   column begins at "left" and the last one ends at "right"; "padding" is the
 *   room between two blocks, and twice of it is between two groups
 *
 * d3-sankey finds how high the blocks of a column are placed, so that the
 * bands between them are as level as possible. It makes a band as wide at one
 * end as at the other; here each end has a width of its own.
 *
 * Needs vendor/d3-array and vendor/d3-sankey.
 */
window.ppSankeyLayout = (function () {
    'use strict';

    /** How far a band without a block at one of its ends reaches, as a part of the room between two columns. */
    const OPEN_PART = 0.3;
    const LONGEST_OPEN = 44;

    /**
     * The nodes of d3-sankey, column by column. Before each group stands one
     * without a height, which keeps it apart from the group before it.
     */
    function nodesOf(data) {
        const nodes = [];
        const byId = new Map();
        // without a height as well, one per column: d3-sankey counts the columns by what is linked
        const tops = data.columns.map(function (_, column) {
            return { column: column, fixedValue: 0 };
        });

        tops.forEach(function (top, column) {
            let group = null;
            nodes.push(top);

            data.blocks.forEach(function (block) {
                if (block.column !== column) {
                    return;
                }
                const name = block.group || '';
                if (group !== null && name !== group) {
                    nodes.push({ column: column, fixedValue: 0 });
                }
                const node = { column: column, fixedValue: Math.max(block.value, 0), isFirst: name !== group };
                group = name;
                nodes.push(node);
                byId.set(block.id, node);
            });
        });

        return { all: nodes, tops: tops, byId: byId };
    }

    /** An end of a band that is in the open. */
    function isMissing(id) {
        return id === undefined || id === null;
    }

    /** Places the ends of some bands below each other, from the top of their block on. */
    function stack(block, ends, scale) {
        let top = block.top;
        ends.forEach(function (end) {
            end.place.top = top;
            top += end.amount * scale;
            end.place.bottom = top;
        });
    }

    function of(data, area) {
        const nodes = nodesOf(data);
        const count = data.columns.length;
        const step = count > 1 ? (area.right - area.left - area.blockWidth) / (count - 1) : 0;
        const open = count > 1 ? Math.min((step - area.blockWidth) * OPEN_PART, LONGEST_OPEN) : LONGEST_OPEN;

        // a band of a block that does not exist, or that does not go to the next column, is left out
        const bands = data.bands.map(function (band, index) {
            return {
                index: index,
                from: isMissing(band.from) ? null : nodes.byId.get(band.from),
                to: isMissing(band.to) ? null : nodes.byId.get(band.to),
                start: Math.max(band.start || 0, 0),
                end: Math.max(band.end || 0, 0),
            };
        }).filter(function (band) {
            return band.from !== undefined && band.to !== undefined && (band.from || band.to)
                && (!band.from || !band.to || band.to.column === band.from.column + 1);
        });

        const links = bands.filter(function (band) {
            return band.from && band.to;
        }).map(function (band) {
            return { source: band.from, target: band.to, value: band.start };
        });
        nodes.tops.slice(1).forEach(function (top, index) {
            links.push({ source: nodes.tops[index], target: top, value: 0 });
        });

        const hasValue = nodes.all.some(function (node) {
            return node.fixedValue > 0;
        });
        if (hasValue) {
            window.d3.sankey()
                .nodeAlign(function (node) { return node.column; })
                .nodeSort(function (a, b) { return a.index - b.index; })
                .nodeWidth(area.blockWidth)
                .nodePadding(area.padding)
                .extent([[area.left, area.top], [area.right, area.bottom]])({ nodes: nodes.all, links: links });
        }

        const highest = nodes.all.reduce(function (most, node) {
            return node.fixedValue > most.fixedValue ? node : most;
        }, { fixedValue: 0 });
        const scale = hasValue ? (highest.y1 - highest.y0) / highest.fixedValue : 0;

        const blocks = data.blocks.map(function (block) {
            const node = nodes.byId.get(block.id);
            const left = area.left + block.column * step;
            node.place = {
                left: left,
                right: left + area.blockWidth,
                top: hasValue ? node.y0 : area.top,
                bottom: hasValue ? node.y1 : area.top,
                isFirstOfGroup: node.isFirst,
            };
            return node.place;
        });

        const drawn = bands.map(function (band) {
            const from = band.from && band.from.place;
            const to = band.to && band.to.place;
            return {
                index: band.index,
                isOpen: !from || !to,
                left: { x: from ? from.right : to.left - open },
                right: { x: to ? to.left : from.right + open },
            };
        });

        // at each block the bands are in the order of the blocks they lead to, the open one is the last
        nodes.byId.forEach(function (node) {
            [['from', 'to', 'left', 'start'], ['to', 'from', 'right', 'end']].forEach(function (side) {
                const ends = [];
                bands.forEach(function (band, index) {
                    if (band[side[0]] === node) {
                        const other = band[side[1]];
                        ends.push({
                            place: drawn[index][side[2]],
                            amount: band[side[3]],
                            height: other ? other.place.top : Infinity,
                        });
                    }
                });
                ends.sort(function (a, b) {
                    return a.height === b.height ? 0 : a.height - b.height;
                });
                stack(node.place, ends, scale);
            });
        });

        // the end in the open is as wide as the one at the block
        drawn.forEach(function (band) {
            if (band.left.top === undefined) {
                Object.assign(band.left, { top: band.right.top, bottom: band.right.bottom });
            } else if (band.right.top === undefined) {
                Object.assign(band.right, { top: band.left.top, bottom: band.left.bottom });
            }
        });

        return { blocks: blocks, bands: drawn };
    }

    return { of: of };
})();
