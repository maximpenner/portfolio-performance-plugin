/*
 * Runs the scripts of calculating/ outside of a page, for the tests:
 *
 *     node run_scripts.js <script> ... < calls
 *     gjs run_scripts.js <script> ... < calls
 *
 * The scripts are loaded in this order, as in the page. The calls are JSON:
 * [["ppTaxSale", "saleOf", [<argument>, ...]], ...]. What they return is
 * written as one JSON array, with "NaN" and "Infinity" as texts.
 */
(function () {
    'use strict';

    const isNode = typeof process === 'object' && typeof require === 'function';

    function read(path) {
        if (isNode) {
            // 0 is stdin; its name in /dev is not known to every system
            return require('fs').readFileSync(path === null ? 0 : path, 'utf8');
        }
        const content = imports.gi.GLib.file_get_contents(path === null ? '/dev/stdin' : path)[1];
        return new TextDecoder().decode(content);
    }

    if (typeof window === 'undefined') {
        // only gjs has one
        globalThis.window = globalThis;
    }
    (isNode ? process.argv.slice(2) : ARGV).forEach(function (path) {
        // not within this function: each script finds only what the ones before it left in window
        (0, eval)(read(path));
    });

    const results = JSON.parse(read(null)).map(function (call) {
        return window[call[0]][call[1]].apply(null, call[2]);
    });

    // JSON has no such numbers and would write null for them, as for a figure that is missing on purpose
    const text = JSON.stringify(results, function (_, value) {
        return typeof value === 'number' && !isFinite(value) ? String(value) : value;
    });
    (isNode ? console.log : print)(text);
})();
