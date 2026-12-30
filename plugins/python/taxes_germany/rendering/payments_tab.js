/*
 * The tab "Tax Payments": what was owed and paid, the payments that are only
 * suggested, and what every payment was for.
 */
(function () {
    'use strict';

    const page = window.ppTaxPage;
    const data = page.data;
    const texts = page.texts;
    const fields = page.fields;
    const entries = page.entries;
    const assignment = window.ppTaxAssignment;

    const payments = new Map(data.payments.map((payment) => [payment.id, payment]));
    const places = new Map(data.rows.map((row) => [row.id, row]));

    /**
     * Shows the lines of a table that have something to say.
     *
     * @param {string} name - of the table, see listed() in figures.py
     * @param {Array<{element: Element, write: function(object): boolean}>} lines - "write" gets the results, fills the
     *        line and returns whether it is shown
     */
    function showLines(name, lines) {
        // without transactions there is no table either
        if (page.part(name)) {
            page.show(function (results) {
                lines.forEach((line) => { line.element.hidden = !line.write(results); });
                page.list(name, lines.some((line) => !line.element.hidden));
            });
        }
    }

    // ------------------------------------------------------- owed and paid

    /** The rows one line stands for: those of a bank in Germany, or all those of a tax return. */
    function rowsOf(name, results) {
        return results.rows.filter((row) => row.isFund
            && entries.potsId(row.year, row.isAbroad ? null : row.portfolio) === name);
    }

    function totalOf(name, results) {
        return results.abroad[name] || results.accounts[name];
    }

    /** What was paid from one cash account, and the reference of each payment. */
    function sourceLine(source) {
        return page.line([
            page.words(page.joined([data.names[source.account] || '', fields.format(source.amount, 2)])),
            ...source.payments.map((id) => page.copyable(payments.get(id).reference)),
        ]);
    }

    /** Adds a payment to the rows of a line. Returns what is wrong, see payment_form.js. */
    function addTo(name, reference, amount) {
        const payment = page.paymentOf(reference);
        const results = page.results();
        const rows = rowsOf(name, results);

        if (!payment) {
            return texts.unknownReference;
        }
        if (rows.some((row) => row.payments.some((part) => part.payment === payment.id))) {
            return texts.addedTwice;
        }

        // of a tax that is not known nothing is open
        const open = totalOf(name, results).open || 0;
        const paid = amount === null ? assignment.likelyPart(payment.amount, open) : amount;
        if (paid === 0) {
            return texts.nothingOpen;
        }

        assignment.splitByOpen(paid, rows).forEach(function (part, index) {
            if (part !== 0) {
                entries.add(rows[index].id, payment.id, part);
            }
        });
        return '';
    }

    showLines('occasions', page.all('[data-tax-occasion]').map(function (place) {
        const name = place.dataset.taxOccasion;
        const line = place.closest('tr');
        const sources = page.inside(line, 'paid-from');
        // the year that is not over has no fields
        const field = page.inside(line, 'amount');

        if (field) {
            window.ppTaxPaymentForm(line, 'reference', (reference, amount) => addTo(name, reference, amount));
        }

        return {
            element: line,
            write: function (results) {
                // whatever is owed: a fund was held at the end of the year
                const isShown = rowsOf(name, results).length > 0;

                if (isShown) {
                    const total = totalOf(name, results);
                    sources.replaceChildren(...total.paidFrom.map(sourceLine));
                    if (field) {
                        field.placeholder = total.open === null ? data.missing : fields.format(total.open, 2);
                    }
                }
                return isShown;
            },
        };
    }));

    // --------------------------------------------------------- suggestions

    function accept(suggestion) {
        suggestion.parts.forEach((part) => entries.add(part.row, suggestion.payment, null));
    }

    function ignore(suggestion) {
        suggestion.parts.forEach((part) => entries.remove(part.row, suggestion.payment));
    }

    /** One of the two, and then what follows from it. */
    function decide(decision, suggestion) {
        return function () {
            decision(suggestion);
            page.changed();
        };
    }

    const suggestions = page.part('suggestions');

    if (suggestions) {
        const lines = fields.rows(suggestions.querySelector('table'));

        page.part('accept-all').addEventListener('click', function () {
            page.results().suggestions.forEach(accept);
            page.changed();
        });

        page.show(function (results) {
            suggestions.hidden = results.suggestions.length === 0;
            lines.clear();

            results.suggestions.forEach(function (suggestion) {
                const payment = payments.get(suggestion.payment);

                lines.add([
                    payment.date,
                    page.words(payment.subject),
                    { value: payment.amount, figure: { decimals: 2 } },
                    page.copyable(payment.reference),
                    page.words(partsText(suggestion.parts)),
                    page.line([
                        page.button(texts.accept, decide(accept, suggestion)),
                        page.button(texts.ignore, decide(ignore, suggestion)),
                        page.button(texts.assign, () => window.ppTaxPaymentWindow(suggestion.payment)),
                    ]),
                ]);
            });
        });
    }

    // -------------------------------------------------------- all payments

    /** What a payment was for, in a few words: the only one of a year by its name, several of them by their number. */
    function partsText(parts) {
        const years = new Map();
        parts.forEach(function (part) {
            const year = places.get(part.row).year;
            years.set(year, (years.get(year) || []).concat(part));
        });

        return Array.from(years, ([year, ofYear]) => (ofYear.length === 1 ? page.nameOf(ofYear[0].row) : page.joined([
            page.fill(texts.ofYear, { year: year }), page.fill(texts.securities, { count: ofYear.length }),
        ]))).join('; ');
    }

    showLines('payments', page.all('[data-tax-payment]').map(function (place) {
        const payment = payments.get(place.dataset.taxPayment);
        const line = place.closest('tr');
        const button = line.querySelector('button[data-tax-assign]');

        button.addEventListener('click', () => window.ppTaxPaymentWindow(payment.id));

        return {
            element: line,
            write: function (results) {
                const assigned = results.payments[payment.id];
                const parts = assigned ? assigned.parts : [];

                button.textContent = parts.length > 0 ? texts.change : texts.assign;
                place.textContent = parts.length > 0 ? page.joined([partsText(parts), texts[parts[0].how]]) : '';
                // a deposit or a withdrawal is a payment of tax only if it was added as one
                return payment.isTax || assigned !== undefined;
            },
        };
    }));
})();
