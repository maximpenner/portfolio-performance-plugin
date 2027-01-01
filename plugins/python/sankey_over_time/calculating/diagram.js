/*
 * Puts the blocks and bands of the diagram together from the holdings and the
 * way of the shares between them. Nothing of a page is used here, so it can
 * run outside of one.
 *
 *   window.holdingsDiagram.of(data, { measure: 'value', limit: 0.02 })
 *
 * - "data": "holdings" and "flows" as rendering/page.py writes them; days,
 *   accounts and securities are places in lists, counted from 0
 * - "measure": "value" for what the shares are worth, "paid" for what was paid
 *   for them
 * - "limit": a security that was never worth this part of everything at the
 *   end of a day is combined with the others like it
 *
 * The blocks come back day by day, account by account, and the security that
 * was worth most first. The combined ones have the security null.
 */
window.holdingsDiagram = (function () {
    'use strict';

    const SUMS = ['shares', 'value', 'paid', 'valueBefore', 'valueAfter', 'received'];

    function addTo(map, key, amount) {
        map.set(key, (map.get(key) || 0) + amount);
    }

    /** The securities that are combined. One alone stays as it is: nothing would be gained. */
    function smallOnes(holdings, limit) {
        const totals = new Map();
        const values = new Map();
        holdings.forEach(function (holding) {
            addTo(totals, holding.day, holding.value);
            addTo(values, holding.day + '/' + holding.security, holding.value);
        });

        const small = new Set();
        const large = new Set();
        holdings.forEach(function (holding) {
            const value = values.get(holding.day + '/' + holding.security);
            const isLarge = value >= limit * totals.get(holding.day);
            (isLarge ? large : small).add(holding.security);
        });
        large.forEach(function (security) {
            small.delete(security);
        });
        return small.size > 1 ? small : new Set();
    }

    /** Entries with the same key as one, with the sums of their figures and the securities in it. */
    function combined(entries, keyOf) {
        const found = new Map();

        entries.forEach(function (entry) {
            const key = keyOf(entry);
            if (!found.has(key)) {
                found.set(key, Object.assign({}, entry, { id: key, members: [] }));
                SUMS.forEach(function (name) {
                    if (typeof entry[name] === 'number') {
                        found.get(key)[name] = 0;
                    }
                });
            }
            const sum = found.get(key);
            SUMS.forEach(function (name) {
                if (typeof entry[name] === 'number') {
                    sum[name] += entry[name];
                }
            });
            sum.hasDeliveries = Boolean(sum.hasDeliveries || entry.hasDeliveries);
            sum.members.push(entry.member);
        });

        return Array.from(found.values());
    }

    function of(data, choice) {
        const small = smallOnes(data.holdings, choice.limit);

        function shown(entry) {
            return Object.assign({}, entry, {
                security: small.has(entry.security) ? null : entry.security,
                member: entry.security,
            });
        }

        function idOf(day, account, security) {
            return [day, account, security === null ? 'other' : security].join('/');
        }

        const blocks = combined(data.holdings.map(shown), function (entry) {
            return idOf(entry.day, entry.account, entry.security);
        });
        blocks.forEach(function (block) {
            block.size = choice.measure === 'paid' ? block.paid : block.value;
        });
        blocks.sort(function (a, b) {
            return a.day - b.day || a.account - b.account
                || (a.security === null ? 1 : b.security === null ? -1 : a.security - b.security);
        });

        const bands = combined(data.flows.map(shown), function (entry) {
            return [idOf(entry.day, entry.source, entry.security), entry.target].join('>');
        });
        bands.forEach(function (band) {
            const isPaid = choice.measure === 'paid';
            if (band.source !== null) {
                band.from = idOf(band.day - 1, band.source, band.security);
                band.start = isPaid ? band.paid : band.valueBefore;
            }
            if (band.target !== null) {
                band.to = idOf(band.day, band.target, band.security);
                band.end = isPaid ? band.paid : band.valueAfter;
            }
        });

        return { blocks: blocks, bands: bands };
    }

    return { of: of };
})();
