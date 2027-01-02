/*
 * Draws the diagram that is chosen above it, and writes what hovering over its
 * blocks and bands shows. The blocks and bands are put together by diagram.js.
 */
(function () {
    'use strict';

    const data = JSON.parse(document.getElementById('sankey-data').textContent);
    const texts = data.texts;
    const diagram = document.querySelector('pp-sankey');
    const measure = document.getElementById('sankey-measure');
    const colors = document.getElementById('sankey-colors');
    const limit = document.getElementById('sankey-limit');
    const keep = document.getElementById('sankey-keep');
    const lines = document.getElementById('sankey-lines');
    const turns = document.getElementById('sankey-turns');

    // read once: the columns and how figures are written are the same in every diagram
    const made = JSON.parse(diagram.querySelector('[type="application/json"]').textContent);

    /** Of the palette, in its order. What comes after them, and what is combined, is gray. */
    const COLORS = ['blue', 'orange', 'purple', 'green', 'pink', 'yellow', 'teal', 'red'];
    const REST = 'gray';

    const SHARE_DECIMALS = 2;
    /** of the securities that are combined, in the details */
    const MOST_NAMES = 8;

    // only to write figures: nothing that is entered here is kept
    const fields = window.ppFields({ format: data.format, key: 'holdings' });

    /** "{security}, up to {after}" with what is handed over */
    function filled(text, contents) {
        return text.replace(/\{(\w+)\}/g, function (_, name) {
            return contents[name];
        });
    }

    function amount(value) {
        return fields.amount(value, data.currency);
    }

    /** "+12.00 EUR (+3.40 %)" */
    function change(before, after) {
        const text = fields.format(after - before, 2, true) + ' ' + data.currency;
        return before > 0
            ? text + ' (' + fields.format((after / before - 1) * 100, SHARE_DECIMALS, true) + ' %)'
            : text;
    }

    function nameOf(entry) {
        return entry.security === null ? texts.other : data.securities[entry.security];
    }

    function colorOf(entry, account) {
        const place = colors.value === 'account' ? account : entry.security;
        return place === null || place >= COLORS.length ? REST : COLORS[place];
    }

    // ------------------------------------------------------------- details

    /** How many shares, or which securities if several are combined. */
    function contentOf(entry) {
        if (entry.security !== null) {
            return [[texts.shares, fields.plain(entry.shares, 0)]];
        }
        const names = entry.members.filter(function (member, place) {
            return entry.members.indexOf(member) === place;
        }).sort(function (a, b) {
            return a - b;
        }).map(function (member) {
            return data.securities[member];
        });
        const more = names.length - MOST_NAMES;

        return [[
            texts.securities,
            names.slice(0, MOST_NAMES).join(', ')
                + (more > 0 ? ' ' + filled(texts.more, { count: more }) : ''),
        ]];
    }

    function detailsOfBlock(block) {
        return [
            [texts.account, data.accounts[block.account]],
            ...contentOf(block),
            ...(block.security === null ? [] : [[texts.price, amount(block.price)]]),
            [texts.value, amount(block.value)],
            [texts.paid, amount(block.paid)],
            [texts.gain, change(block.paid, block.value)],
        ];
    }

    /** What else came into the account of a band and left it, of the same security in the same time. */
    function besides(band, bands) {
        return bands.filter(function (other) {
            return other.day === band.day && other.security === band.security
                && ((other.source === null && other.target === band.target)
                    || (other.target === null && other.source === band.source));
        }).map(function (other) {
            const isComing = other.source === null;
            const label = isComing
                ? (other.hasDeliveries ? texts.cameDelivered : texts.came)
                : (other.hasDeliveries ? texts.leftDelivered : texts.left);
            const worth = amount(isComing ? other.paid : other.received);
            const shares = fields.plain(other.shares, 0);

            return [label, band.security === null ? worth : shares + ' (' + worth + ')'];
        });
    }

    function detailsOfBand(band, bands) {
        const before = { day: data.days[band.day - 1] };
        const after = { day: data.days[band.day] };

        if (band.source === null) {
            return [
                [texts.to, data.accounts[band.target]],
                ...contentOf(band),
                [band.hasDeliveries ? texts.cameDelivered : texts.came, amount(band.paid)],
                [filled(texts.valueOn, after), amount(band.valueAfter)],
            ];
        }
        if (band.target === null) {
            return [
                [texts.from, data.accounts[band.source]],
                ...contentOf(band),
                [texts.paid, amount(band.paid)],
                [filled(texts.valueOn, before), amount(band.valueBefore)],
                [band.hasDeliveries ? texts.leftDelivered : texts.left, amount(band.received)],
            ];
        }

        const isMoved = band.source !== band.target;
        return [
            isMoved
                ? [texts.from, filled(texts.moved, {
                    from: data.accounts[band.source],
                    to: data.accounts[band.target],
                })]
                : [texts.account, data.accounts[band.source]],
            ...contentOf(band),
            [filled(texts.valueOn, before), amount(band.valueBefore)],
            [filled(texts.valueOn, after), amount(band.valueAfter)],
            [texts.change, change(band.valueBefore, band.valueAfter)],
            [texts.paid, amount(band.paid)],
            ...besides(band, bands),
        ];
    }

    function titleOf(band) {
        return filled(band.day > 0 ? texts.since : texts.until, {
            security: nameOf(band),
            before: data.days[band.day - 1],
            after: data.days[band.day],
        });
    }

    // ------------------------------------------------------------- diagram

    /** The names of the colors in the order of the palette, and the gray one last if it is there. */
    function legendOf(blocks) {
        const names = colors.value === 'account' ? data.accounts : data.securities;
        const shown = new Set();
        let hasRest = false;

        blocks.forEach(function (block) {
            const place = colors.value === 'account' ? block.account : block.security;
            if (place === null || place >= COLORS.length) {
                hasRest = true;
            } else {
                shown.add(place);
            }
        });

        const legend = Array.from(shown).sort(function (a, b) {
            return a - b;
        }).map(function (place) {
            return { label: names[place], color: COLORS[place] };
        });
        return hasRest ? legend.concat({ label: texts.otherColors, color: REST }) : legend;
    }

    function show() {
        const parts = window.holdingsDiagram.of(data, {
            measure: measure.value,
            limit: Number(limit.value) / 100,
        });

        function traceOf(entry) {
            return entry.security === null ? 'other' : String(entry.security);
        }

        diagram.update(Object.assign({}, made, {
            blocks: parts.blocks.map(function (block) {
                return {
                    id: block.id,
                    column: block.day,
                    group: data.accounts[block.account],
                    label: nameOf(block),
                    value: block.size,
                    color: colorOf(block, block.account),
                    trace: traceOf(block),
                    details: detailsOfBlock(block),
                };
            }),
            bands: parts.bands.map(function (band) {
                return {
                    from: band.from,
                    to: band.to,
                    start: band.start,
                    end: band.end,
                    label: titleOf(band),
                    color: colorOf(band, band.source === null ? band.target : band.source),
                    trace: traceOf(band),
                    details: detailsOfBand(band, parts.bands),
                };
            }),
            legend: legendOf(parts.blocks),
            lanes: keep.checked ? data.accounts : undefined,
            lines: lines.checked ? data.accounts : undefined,
            fewestTurns: turns.checked,
        }));
    }

    [measure, colors, limit, keep, lines, turns].forEach(function (choice) {
        choice.addEventListener('change', show);
    });
    show();
})();
