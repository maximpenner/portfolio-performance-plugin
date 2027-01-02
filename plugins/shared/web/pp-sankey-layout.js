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
 *   room between two blocks, and twice of it is between two groups, or three
 *   times if there is a line between them
 *
 *   window.ppSankeyLayout.mostBlocks(data)
 *
 * tells for how many blocks below each other the diagram needs room, and
 *
 *   window.ppSankeyLayout.gapsOf(data, area)
 *
 * how much of it is between two blocks and between two groups.
 *
 * d3-sankey finds how high the blocks of a column are placed, so that the
 * bands between them are as level as possible. It makes a band as wide at one
 * end as at the other; here each end has a width of its own. With "lanes" in
 * the data it is not asked: each group then has the same place in all columns.
 * With "lines" there are also the heights of the lines between the groups, one
 * for each column.
 *
 * Needs vendor/d3-array and vendor/d3-sankey.
 */
window.ppSankeyLayout = (function () {
    'use strict';

    /** How far a band without a block at one of its ends reaches, as a part of the room between two columns. */
    const OPEN_PART = 0.3;
    const LONGEST_OPEN = 44;
    /** of the height, for the room between the blocks in lanes, however many blocks there are */
    const MOST_PADDING = 0.5;
    /** halvings until the scale of the lanes is found, far more exact than a pixel */
    const SEARCH_STEPS = 50;

    /** The room between two groups, in paddings. */
    function paddingsOf(data) {
        return data.lines ? 3 : 2;
    }

    /**
     * The nodes of d3-sankey, column by column. Before each group stand some
     * without a height, which keep it apart from the group before it.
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
                    for (let count = 1; count < paddingsOf(data); count++) {
                        nodes.push({ column: column, fixedValue: 0 });
                    }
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

    /**
     * The groups from the top to the bottom, each with its blocks in every
     * column that has some. Those that "names" does not have are the last.
     */
    function groupsOf(data, names) {
        const lanes = new Map(names.map(function (name) {
            return [name, new Map()];
        }));
        data.blocks.forEach(function (block) {
            const name = block.group || '';
            if (!lanes.has(name)) {
                lanes.set(name, new Map());
            }
            const columns = lanes.get(name);
            columns.set(block.column, (columns.get(block.column) || []).concat(block));
        });

        return Array.from(lanes.values()).filter(function (columns) {
            return columns.size;
        }).map(function (columns) {
            return Array.from(columns.values());
        });
    }

    function most(numbers) {
        return numbers.reduce(function (highest, number) {
            return Math.max(highest, number);
        }, 0);
    }

    function lengthOf(blocks) {
        return blocks.length;
    }

    function mostBlocks(data) {
        if (data.lanes) {
            return groupsOf(data, data.lanes).reduce(function (sum, columns) {
                return sum + most(columns.map(lengthOf));
            }, 0);
        }
        return most(data.columns.map(function (_, column) {
            return data.blocks.filter(function (block) {
                return block.column === column;
            }).length;
        }));
    }

    /**
     * The room between two blocks and between two groups, in pixels. In lanes it
     * is less if there are very many blocks.
     */
    function gapsOf(data, area) {
        const apart = paddingsOf(data);
        let padding = area.padding;

        if (data.lanes) {
            const count = groupsOf(data, data.lanes).length;
            const all = mostBlocks(data) - count + (count - 1) * apart;
            padding = Math.min(padding, (area.bottom - area.top - area.padding) * MOST_PADDING / Math.max(all, 1));
        }
        return { blocks: padding, groups: apart * padding };
    }

    /**
     * Gives the nodes of the blocks their heights: each group has a lane of its
     * own, as high as the group is in the column where it is highest. What a
     * group does not need of it stays empty.
     *
     * Returns how many pixels one unit of the values has.
     */
    function placeInLanes(data, byId, area) {
        const lanes = groupsOf(data, data.lanes);
        const gaps = gapsOf(data, area);
        const top = area.top + area.padding;
        const room = area.bottom - top;

        function heightOf(columns, scale) {
            return most(columns.map(function (blocks) {
                return blocks.reduce(function (sum, block) {
                    return sum + byId.get(block.id).fixedValue * scale;
                }, (blocks.length - 1) * gaps.blocks);
            }));
        }

        function heightOfAll(scale) {
            return lanes.reduce(function (sum, columns) {
                return sum + heightOf(columns, scale);
            }, (lanes.length - 1) * gaps.groups);
        }

        // the largest scale at which all lanes have room; at the upper one the highest block alone fills it
        let scale = 0;
        let above = room / most(data.blocks.map(function (block) {
            return byId.get(block.id).fixedValue;
        }));
        for (let count = 0; count < SEARCH_STEPS; count++) {
            const between = (scale + above) / 2;
            if (heightOfAll(between) > room) {
                above = between;
            } else {
                scale = between;
            }
        }

        let start = top;
        lanes.forEach(function (columns) {
            columns.forEach(function (blocks) {
                let y = start;
                blocks.forEach(function (block) {
                    const node = byId.get(block.id);
                    node.y0 = y;
                    node.y1 = y + node.fixedValue * scale;
                    y = node.y1 + gaps.blocks;
                });
            });
            start += heightOf(columns, scale) + gaps.groups;
        });
        return scale;
    }

    /** The same by d3-sankey: the bands are as level as possible. */
    function placeLevel(nodes, links, area) {
        window.d3.sankey()
            .nodeAlign(function (node) { return node.column; })
            .nodeSort(function (a, b) { return a.index - b.index; })
            .nodeWidth(area.blockWidth)
            .nodePadding(area.padding)
            .extent([[area.left, area.top], [area.right, area.bottom]])({ nodes: nodes, links: links });

        const highest = nodes.reduce(function (tallest, node) {
            return node.fixedValue > tallest.fixedValue ? node : tallest;
        });
        return (highest.y1 - highest.y0) / highest.fixedValue;
    }

    /**
     * The lines between the groups, each with its height in every column. They are
     * level as far as the groups leave room for it. On its way from one column to
     * the next a line bends like a band, so only bands that lead to another group
     * cross it.
     */
    function linesOf(data, byId, area) {
        const padding = gapsOf(data, area).blocks;
        const edges = groupsOf(data, data.lines).map(function (columns) {
            const tops = data.columns.map(function () { return Infinity; });
            const bottoms = data.columns.map(function () { return -Infinity; });
            columns.forEach(function (blocks) {
                const column = blocks[0].column;
                tops[column] = byId.get(blocks[0].id).place.top;
                bottoms[column] = byId.get(blocks[blocks.length - 1].id).place.bottom;
            });
            return { tops: tops, bottoms: bottoms };
        });

        /** Between which heights a line can be: below what is above it, and above the name of the next group. */
        function roomOf(index, column) {
            const bottom = Math.max.apply(null, edges.slice(0, index).map(function (group) {
                return group.bottoms[column];
            }));
            const top = Math.min.apply(null, edges.slice(index).map(function (group) {
                return group.tops[column];
            }));
            const highest = Math.max(bottom, area.top - 2 * padding);
            const lowest = Math.min(top, area.bottom + 2 * padding);
            // d3-sankey moves blocks closer together if it has to
            const upper = highest + Math.min(padding, (lowest - highest) / 3);
            return { upper: upper, lower: Math.max(upper, lowest - 2 * padding) };
        }

        return edges.slice(1).map(function (_, index) {
            const rooms = data.columns.map(function (_, column) {
                return roomOf(index + 1, column);
            });
            // in lanes one height fits everywhere, otherwise it is changed from the last column on where it has to be
            let y = data.lanes
                ? Math.min.apply(null, rooms.map(function (room) { return room.lower; }))
                : rooms[rooms.length - 1].lower;
            return rooms.reduceRight(function (heights, room) {
                y = Math.min(Math.max(y, room.upper), room.lower);
                return [y].concat(heights);
            }, []);
        });
    }

    /** Puts the bands at the side of each block below each other, and gives the ones in the open their width. */
    function placeEnds(bands, drawn, scale) {
        // at each block the bands are in the order of the blocks they lead to, the open one is the last
        const ends = new Map();
        bands.forEach(function (band, index) {
            [['from', 'to', 'left', 'start'], ['to', 'from', 'right', 'end']].forEach(function (side) {
                const node = band[side[0]];
                const other = band[side[1]];
                if (!node) {
                    return;
                }
                if (!ends.has(node)) {
                    ends.set(node, { left: [], right: [] });
                }
                ends.get(node)[side[2]].push({
                    place: drawn[index][side[2]],
                    amount: band[side[3]],
                    height: other ? other.place.top : Infinity,
                });
            });
        });
        ends.forEach(function (sides, node) {
            [sides.left, sides.right].forEach(function (side) {
                side.sort(function (a, b) {
                    return a.height === b.height ? 0 : a.height - b.height;
                });
                stack(node.place, side, scale);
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
        let scale = 0;
        if (hasValue) {
            scale = data.lanes ? placeInLanes(data, nodes.byId, area) : placeLevel(nodes.all, links, area);
        }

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

        placeEnds(bands, drawn, scale);

        return { blocks: blocks, bands: drawn, lines: data.lines ? linesOf(data, nodes.byId, area) : [] };
    }

    return { of: of, mostBlocks: mostBlocks, gapsOf: gapsOf };
})();
