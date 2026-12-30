/*
 * The tab "Tax Payments": what was owed and paid for the Vorabpauschale, the
 * payments that are only suggested, and what every payment was for. The sales
 * have a script of their own, sales_section.js.
 */
(function () {
    'use strict';

    const page = window.ppTaxPage;
    const data = page.data;
    const texts = page.texts;
    const entries = page.entries;
    const paidLines = window.ppTaxPaidLines;

    const payments = new Map(data.payments.map((payment) => [payment.id, payment]));

    // ------------------------------------------------------- owed and paid

    /** The rows one line stands for: those of a bank in Germany, or all those of a tax return. */
    function rowsOf(name, results) {
        return results.rows.filter((row) => row.isFund
            && entries.potsId(row.year, row.isAbroad ? null : row.portfolio) === name);
    }

    function totalOf(name, results) {
        return results.abroad[name] || results.accounts[name];
    }

    paidLines.showLines('occasions', page.all('[data-tax-occasion]').map(function (place) {
        const name = place.dataset.taxOccasion;
        const line = place.closest('tr');

        paidLines.connect(line, function (results) {
            const total = totalOf(name, results);
            return { rows: rowsOf(name, results), open: total ? total.open : null };
        });

        return {
            element: line,
            write: function (results) {
                // whatever is owed: a fund was held at the end of the year
                const isShown = rowsOf(name, results).length > 0;

                if (isShown) {
                    paidLines.writeSources(line, totalOf(name, results).paidFrom);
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
        const lines = page.fields.rows(suggestions.querySelector('table'));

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

    /**
     * What a payment was for, in a few words: the only one of a year by its name, several of them by their number. The
     * Vorabpauschalen of a year are one group, its sales and its income another one.
     */
    function partsText(parts) {
        const groups = new Map();
        parts.forEach(function (part) {
            const name = page.isEvent(part.row) + ' ' + page.yearOf(part.row);
            groups.set(name, (groups.get(name) || []).concat(part.row));
        });

        return Array.from(groups.values(), function (ids) {
            const year = page.yearOf(ids[0]);

            if (ids.length === 1) {
                return page.nameOf(ids[0]);
            }
            if (page.isEvent(ids[0])) {
                return page.fill(texts.eventsOfYear, { year: year, count: ids.length });
            }
            return page.joined([
                page.fill(texts.ofYear, { year: year }), page.fill(texts.securities, { count: ids.length }),
            ]);
        }).join('; ');
    }

    paidLines.showLines('payments', page.all('[data-tax-payment]').map(function (place) {
        const payment = payments.get(place.dataset.taxPayment);
        const line = place.closest('tr');
        const button = line.querySelector('button[data-tax-assign]');

        button.addEventListener('click', () => window.ppTaxPaymentWindow(payment.id));

        return {
            element: line,
            write: function (results) {
                const assigned = results.payments[payment.id];
                const parts = assigned ? assigned.parts : [];
                const ways = Array.from(new Set(parts.map((part) => texts[part.how])));

                button.textContent = parts.length > 0 ? texts.change : texts.assign;
                place.textContent = parts.length > 0 ? page.joined([partsText(parts)].concat(ways)) : '';
                // a deposit or a withdrawal is a payment of tax only if it was added as one
                return payment.isTax || assigned !== undefined;
            },
        };
    }));
})();
