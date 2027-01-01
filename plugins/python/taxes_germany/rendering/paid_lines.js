/*
 * What the lists of the tab "Taxable Events" have in common: a section for each
 * year, in one of them with a section for each securities account, and lines
 * that say what was paid and to which a payment can be added by its reference.
 * The places are made in payments_tab.py and owed_section.py.
 */
window.ppTaxPaidLines = (function () {
    'use strict';

    const page = window.ppTaxPage;
    const data = page.data;
    const texts = page.texts;
    const fields = page.fields;
    const entries = page.entries;
    const assignment = window.ppTaxAssignment;

    const payments = new Map(data.payments.map((payment) => [payment.id, payment]));

    /**
     * Shows the lines that have something to say, and the sections that have such a line.
     *
     * @param {string} name - of what is listed, see listed() in figures.py: sections, also one inside of another
     * @param {Array<{element: Element, write: function(object): boolean}>} lines - a line of a table, or a section
     *        that says one thing. "write" gets the results, fills it and returns whether it is shown
     */
    function showLines(name, lines) {
        // without transactions there is nothing to list either
        if (page.part(name)) {
            const sections = page.all('details', page.part(name)).map((section) => ({
                element: section,
                // only where it says how many lines there are
                count: page.inside(section, 'count'),
                lines: lines.filter((line) => section.contains(line.element)),
            }));

            page.show(function (results) {
                lines.forEach((line) => { line.element.hidden = !line.write(results); });
                const counts = sections.map((one) => one.lines.filter((line) => !line.element.hidden).length);

                sections.forEach(function (one, index) {
                    one.element.hidden = counts[index] === 0;
                    if (one.count) {
                        const text = counts[index] === 1 ? texts.payments.one : texts.payments.several;
                        one.count.textContent = page.fill(text, { count: counts[index] });
                    }
                });
                page.list(name, counts.some((count) => count > 0));
            });
        }
    }

    /**
     * Adds a payment to what a line stands for. What it is assigned to already stays, also if that was done
     * automatically.
     *
     * @param {number|null} amount - the part of it that was for this; null: what is likely
     * @param {{rows: Array<object>, open: (number|null)}} owed - of results.js: a Vorabpauschale each, or a sale or
     *        income each, and what is still open of them together
     * @returns {string} what is wrong, see payment_form.js
     */
    function add(reference, amount, owed) {
        const payment = page.paymentOf(reference);

        if (!payment) {
            return texts.unknownReference;
        }
        if (payment.amount === null) {
            return texts.noRate;
        }
        if (owed.rows.some((row) => row.payments.some((part) => part.payment === payment.id))) {
            return texts.addedTwice;
        }

        const assigned = page.results().payments[payment.id] || { parts: [], left: payment.amount };
        // of a tax that is not known nothing is open
        const part = amount === null ? assignment.likelyPart(assigned.left, owed.open || 0) : amount;
        if (amount === null && assigned.left * payment.amount <= 0) {
            return texts.nothingLeft;
        }
        // nothing that a payment can be for is listed
        if (part === 0 || owed.rows.length === 0) {
            return texts.nothingOpen;
        }

        const known = assigned.parts.map((other) => other.row);
        assignment.splitByOpen(part, owed.rows).forEach(function (own, index) {
            if (own !== 0) {
                known.push(owed.rows[index].id);
                entries.setPart(owed.rows[index].id, payment.id, known, own);
            }
        });
        return '';
    }

    /**
     * Connects the fields of a line that add a payment, see payment_fields() in payment_form.py.
     *
     * @param {function(object): {rows: Array<object>, open: (number|null)}} owedOf - gets the results, see add()
     */
    function connect(line, owedOf) {
        const field = page.inside(line, 'amount');

        // the year that is not over has none, and losses from elsewhere have none
        if (field) {
            window.ppTaxPaymentForm(
                line, 'reference', (reference, amount) => add(reference, amount, owedOf(page.results()))
            );
            page.show(function (results) {
                const open = owedOf(results).open;
                field.placeholder = open === null ? data.missing : fields.format(open, 2);
            });
        }
    }

    /**
     * Writes from which cash accounts it was paid, with the reference of each payment.
     *
     * @param {Array<object>} sources - of sourcesOf() in assignment.js
     * @param {number} [booked] - the tax that the bank took with the transaction itself
     * @param {boolean} [canChange] - a button beside each payment opens its window
     */
    function writeSources(line, sources, booked, canChange) {
        const taken = booked ? [page.line([page.words(page.joined([texts.booked, fields.format(booked, 2)]))])] : [];

        const paid = page.byAccount(sources, (source) => source.account).map((source) => page.line([
            page.words(page.joined([data.names[source.account] || '', fields.format(source.amount, 2)])),
            ...[].concat(...source.payments.map((id) => [page.copyable(payments.get(id).reference)].concat(
                canChange ? page.button(texts.change, () => window.ppTaxPaymentWindow(id)) : []
            ))),
        ]));

        page.inside(line, 'paid-from').replaceChildren(...taken, ...paid);
    }

    return {
        showLines: showLines,
        connect: connect,
        writeSources: writeSources,
    };
})();
