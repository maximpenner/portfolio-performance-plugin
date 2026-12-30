/*
 * What the scripts of the page share: the data Python wrote into it, what is
 * entered, and the results of both. After every change everything is calculated
 * again and shown by each script that asked for it:
 *
 *   const page = window.ppTaxPage;
 *   page.show(function (results) { ... });      // called at once, and again after every change
 *   page.entries.setCounted(row, 0);
 *   page.changed();                             // keeps the entry, calculates and shows
 *
 * How Portfolio Performance keeps what is entered is described in
 * "Keeping what is entered" in docs/api/plugin.md. Nothing is calculated here.
 */
window.ppTaxPage = (function () {
    'use strict';

    const data = JSON.parse(document.getElementById('tax-data').textContent);
    const listeners = [];

    /** @returns {Array<Element>} */
    function all(selector, parent) {
        return Array.from((parent || document).querySelectorAll(selector));
    }

    /** An element that Python marked with data-tax-part. */
    function part(name) {
        return document.querySelector('[data-tax-part="' + name + '"]');
    }

    /** Shows this part or, if there is nothing to list, the notice in its place: see listed() in figures.py. */
    function list(name, isAny) {
        part(name).hidden = !isAny;
        part('no-' + name).hidden = isAny;
    }

    /** A place inside of such an element, marked with data-part. */
    function inside(parent, name) {
        return parent.querySelector('[data-part="' + name + '"]');
    }

    const fields = window.ppFields({
        format: data.format,
        file: data.file,
        missing: data.missing,
        kept: function (isKept) {
            document.querySelector('[data-tax-notice="not-kept"]').hidden = isKept;
        },
    });
    const entries = window.ppTaxEntries(data, fields.entered);

    // ------------------------------------------------------------- results

    function calculated() {
        return window.ppTaxResults.calculate(data, fields.entered);
    }

    let results = calculated();

    /** To be called after a change that is kept already. */
    function refresh() {
        results = calculated();
        listeners.forEach((listener) => listener(results));
    }

    /** To be called after an entry was changed. */
    function changed() {
        fields.keep();
        refresh();
    }

    /** To be called after an entry that Python calculates with: says that it counts when the plugin is run again. */
    function openAgain() {
        all('[data-tax-notice="open-again"]').forEach((notice) => { notice.hidden = false; });
    }

    /** @param {function(object)} listener - gets the results, see results.js */
    function show(listener) {
        listeners.push(listener);
        listener(results);
    }

    // --------------------------------------------------------------- texts

    /** The text with the values in place of their names: "{count} open". */
    function fill(text, values) {
        return Object.keys(values).reduce((filled, name) => filled.split('{' + name + '}').join(values[name]), text);
    }

    /** An amount in the currency of the file. */
    function amount(value) {
        return fields.amount(value, data.currency);
    }

    /** Texts one behind the other, without the empty ones. */
    function joined(parts) {
        return parts.filter((part) => part !== '').join(data.texts.separator);
    }

    const rows = new Map(data.rows.map((row) => [row.id, row]));
    const references = new Map(data.payments.map((payment) => [payment.reference, payment]));

    /** The payment a reference stands for, also if it was typed; undefined if it stands for none. */
    function paymentOf(reference) {
        return references.get(reference.trim().toLowerCase());
    }

    /** The name of a Vorabpauschale: its year, its security and its securities account. */
    function nameOf(id) {
        const row = rows.get(id);
        return joined([
            fill(data.texts.ofYear, { year: row.year }), data.names[row.security], data.names[row.portfolio],
        ]);
    }

    // ------------------------------------------------------------ elements

    /** Writes a text into a notice, and hides it without one. */
    function say(place, text) {
        place.textContent = text;
        place.hidden = text === '';
    }

    function button(text, clicked) {
        const element = document.createElement('button');
        element.type = 'button';
        element.className = 'pp-button';
        element.textContent = text;
        element.addEventListener('click', clicked);
        return element;
    }

    /** A text that a click copies, see pp-elements.js. */
    function copyable(text) {
        const element = document.createElement('button');
        element.type = 'button';
        element.className = 'pp-copy';
        element.textContent = text;
        return element;
    }

    /**
     * The lines of a <dl>.
     *
     * @param {Array<Array<string>>} lines - "details" of a payment: name and value. One with a third part is to copy
     */
    function keyValues(lines) {
        return [].concat(...lines.map(function (line) {
            const name = document.createElement('dt');
            const value = document.createElement('dd');
            name.textContent = line[0];
            value.append(line.length > 2 ? copyable(line[1]) : line[1]);
            return [name, value];
        }));
    }

    /** Elements and texts side by side. */
    function line(contents) {
        const element = document.createElement('div');
        element.className = 'tax-line';
        element.append(...contents);
        return element;
    }

    /** The same as words() in figures.py. */
    function words(text) {
        const element = document.createElement('span');
        element.className = 'tax-words';
        element.textContent = text;
        return element;
    }

    /** Puts a text into a field, as if it was typed. */
    function type(field, text) {
        field.value = text;
        field.dispatchEvent(new Event('change'));
    }

    return {
        data: data,
        texts: data.texts,
        fields: fields,
        entries: entries,
        all: all,
        part: part,
        list: list,
        inside: inside,
        results: () => results,
        refresh: refresh,
        changed: changed,
        openAgain: openAgain,
        show: show,
        fill: fill,
        amount: amount,
        joined: joined,
        nameOf: nameOf,
        paymentOf: paymentOf,
        say: say,
        button: button,
        copyable: copyable,
        keyValues: keyValues,
        line: line,
        words: words,
        type: type,
    };
})();
