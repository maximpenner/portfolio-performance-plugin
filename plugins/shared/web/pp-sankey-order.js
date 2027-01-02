/*
 * The order of the groups and blocks of <pp-sankey> in which the bands turn as
 * little as possible. Nothing of a page is used here, so it can run outside of
 * one.
 *
 *   window.ppSankeyOrder.withFewestTurns(data, area)
 *
 * is the data with its blocks in that order, and with "lanes" and "lines" in it
 * if it has them; the data as it is if no order that was tried is better. "data"
 * and "area" are those of pp-sankey-layout.js. A group has the same place in all
 * columns, and in it what has the same "trace" and "label".
 *
 *   window.ppSankeyOrder.turnsOf(bands)
 *
 * tells how much the bands turn that ppSankeyLayout.of() has placed: how far
 * they go up or down, in pixels, and a fixed amount for each that does.
 *
 * There are far too many orders to try them all. From some orders to begin with,
 * each group and each block is moved to where it is best, until no move helps.
 * For this every group has a lane, whose places are found quickly. Without lanes
 * the search goes on from the best of these orders and from the given one, with
 * the places that are drawn.
 *
 * Needs pp-sankey-layout.js.
 */
window.ppSankeyOrder = (function () {
    'use strict';

    /** in pixels: a band that goes up or down by less looks level */
    const LEAST_TURN = 1;
    /** in pixels: one turn less is worth as much as turns that are shorter by this */
    const WORTH_OF_A_TURN = 20;
    /** orders to begin with, one of them the given one */
    const STARTS = 6;
    /**
     * How many orders are tried at most from each one to begin with, times the
     * number of blocks and bands: in lanes, and as they are drawn. Each takes
     * well below a second.
     */
    const MOST_WORK = 1500000;
    const MOST_WORK_DRAWN = 200000;

    /** One that only gets wider or narrower does not turn. */
    function turnOf(top, bottom) {
        const turn = top * bottom > 0 ? Math.min(Math.abs(top), Math.abs(bottom)) : 0;
        return turn < LEAST_TURN ? 0 : turn + WORTH_OF_A_TURN;
    }

    function turnsOf(bands) {
        return bands.reduce(function (sum, band) {
            return sum + turnOf(band.right.top - band.left.top, band.right.bottom - band.left.bottom);
        }, 0);
    }

    /** Numbers from 0 to below 1 that look like chance, and are the same each time. */
    function chance() {
        let state = 1;
        return function () {
            state = state * 48271 % 2147483647;
            return state / 2147483647;
        };
    }

    function shuffled(list, next) {
        const left = list.slice();
        return list.map(function () {
            return left.splice(Math.floor(next() * left.length), 1)[0];
        });
    }

    /**
     * The groups in the order in which they come, each with its entries: the
     * places of the blocks that are the same in several columns.
     */
    function groupsOf(data) {
        const groups = new Map();

        data.blocks.forEach(function (block, index) {
            const name = block.group || '';
            const key = JSON.stringify([block.trace, block.label]);
            if (!groups.has(name)) {
                groups.set(name, { name: name, entries: new Map() });
            }
            const entries = groups.get(name).entries;
            if (!entries.has(key)) {
                entries.set(key, []);
            }
            entries.get(key).push(index);
        });

        return Array.from(groups.values()).map(function (group) {
            return { name: group.name, entries: Array.from(group.entries.values()) };
        });
    }

    /** The data in the order of these groups. */
    function inOrder(data, groups) {
        const names = groups.map(function (group) {
            return group.name;
        });
        return Object.assign({}, data, {
            blocks: groups.flatMap(function (group) {
                return group.entries.flat();
            }).map(function (index) {
                return data.blocks[index];
            }),
            lanes: data.lanes && names,
            lines: data.lines && names,
        });
    }

    /** A function that tells how much the bands turn in an order, with a lane for each group. */
    function measureOf(data, area) {
        const indexes = new Map(data.blocks.map(function (block, index) {
            return [block.id, index];
        }));
        const columns = data.blocks.map(function (block) {
            return block.column;
        });
        const inLanes = Object.assign({}, data, { lanes: [] });
        const gaps = window.ppSankeyLayout.gapsOf(inLanes, area);
        // the heights are the same in every order
        const layout = window.ppSankeyLayout.of(inLanes, area);
        const heights = layout.blocks.map(function (place) {
            return place.bottom - place.top;
        });
        const tops = new Float64Array(data.blocks.length);
        const next = new Float64Array(data.columns.length);

        // a band in the open is level wherever its block is, and the last one at it
        const bands = layout.bands.filter(function (band) {
            return !band.isOpen;
        }).map(function (band) {
            const entry = data.bands[band.index];
            return {
                from: indexes.get(entry.from),
                to: indexes.get(entry.to),
                start: band.left.bottom - band.left.top,
                end: band.right.bottom - band.right.top,
                left: 0,
                right: 0,
            };
        });

        /** The bands at one side of each block. */
        function sidesOf(here, there, size, place) {
            const byBlock = new Map();
            bands.forEach(function (band) {
                byBlock.set(band[here], (byBlock.get(band[here]) || []).concat(band));
            });
            return Array.from(byBlock, function (side) {
                return { block: side[0], bands: side[1], there: there, size: size, place: place };
            });
        }
        const sides = sidesOf('from', 'to', 'start', 'left').concat(sidesOf('to', 'from', 'end', 'right'));

        return function (groups) {
            let start = 0;
            groups.forEach(function (group) {
                let lowest = start;
                next.fill(start);
                group.entries.forEach(function (blocks) {
                    blocks.forEach(function (index) {
                        const column = columns[index];
                        tops[index] = next[column];
                        lowest = Math.max(lowest, tops[index] + heights[index]);
                        next[column] = tops[index] + heights[index] + gaps.blocks;
                    });
                });
                start = lowest + gaps.groups;
            });

            sides.forEach(function (side) {
                let top = tops[side.block];
                side.bands.sort(function (a, b) {
                    return tops[a[side.there]] - tops[b[side.there]];
                });
                side.bands.forEach(function (band) {
                    band[side.place] = top;
                    top += band[side.size];
                });
            });

            return bands.reduce(function (sum, band) {
                const top = band.right - band.left;
                return sum + turnOf(top, top + band.end - band.start);
            }, 0);
        };
    }

    /** Moves each group and each entry to where it is best, until no move helps or as many orders were tried. */
    function improve(groups, measure, most) {
        let fewest = measure(groups);
        let tries = 1;
        let isBetter = true;

        function placeWell(list, entry) {
            let best = list.indexOf(entry);
            list.splice(best, 1);
            for (let place = 0; place <= list.length && tries < most; place++) {
                tries++;
                list.splice(place, 0, entry);
                const found = measure(groups);
                list.splice(place, 1);
                // less by more than what comes from rounding
                if (found < fewest - 0.001) {
                    fewest = found;
                    best = place;
                    isBetter = true;
                }
            }
            list.splice(best, 0, entry);
        }

        while (isBetter && tries < most) {
            isBetter = false;
            [groups].concat(groups.map(function (group) { return group.entries; })).forEach(function (list) {
                list.slice().forEach(function (entry) {
                    placeWell(list, entry);
                });
            });
        }
        return { groups: groups, turns: fewest };
    }

    function best(orders) {
        return orders.reduce(function (one, other) {
            return other.turns < one.turns ? other : one;
        });
    }

    function withFewestTurns(data, area) {
        const given = groupsOf(data);
        const size = data.blocks.length + data.bands.length;
        const next = chance();
        const inLanes = measureOf(data, area);

        function drawn(order) {
            return turnsOf(window.ppSankeyLayout.of(order, area).bands);
        }

        let found = best(Array.from({ length: STARTS }, function (_, start) {
            const groups = (start ? shuffled(given, next) : given).map(function (group) {
                return { name: group.name, entries: start ? shuffled(group.entries, next) : group.entries.slice() };
            });
            return improve(groups, inLanes, MOST_WORK / size);
        }));
        if (!data.lanes) {
            found = best([found.groups, given].map(function (groups) {
                return improve(groups, function (order) {
                    return drawn(inOrder(data, order));
                }, MOST_WORK_DRAWN / size);
            }));
        }

        // the given order stays if no other one is better
        const ordered = inOrder(data, found.groups);
        return drawn(ordered) < drawn(data) ? ordered : data;
    }

    return { withFewestTurns: withFewestTurns, turnsOf: turnsOf };
})();
