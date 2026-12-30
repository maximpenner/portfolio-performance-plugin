/*
 * The window of a payment: everything about the transaction, and what it was
 * for, to change it and to add to it. Its places are made in windows.py.
 *
 *   window.ppTaxPaymentWindow(id);
 */
window.ppTaxPaymentWindow = (function () {
    'use strict';

    const page = window.ppTaxPage;
    const texts = page.texts;
    const fields = page.fields;
    const entries = page.entries;

    const payments = new Map(page.data.payments.map((payment) => [payment.id, payment]));

    const values = page.part('payment-values');
    const parts = page.part('payment-parts');
    const form = page.part('payment-form');
    const choices = page.inside(form, 'choice');

    /** The one that is shown; null before the first time. */
    let shown = null;
    let lines = [];

    function partsOf(results) {
        const assigned = results.payments[shown.id];
        return assigned ? assigned.parts : [];
    }

    // --------------------------------------------------- what it was for

    /** A line for a part of the payment. Another amount in its field makes it one that is entered by hand. */
    function lineOf(part) {
        const line = document.createElement('div');
        const field = document.createElement('input');
        const how = document.createElement('span');
        let amount = part.amount;

        line.className = 'tax-line';
        field.type = 'text';
        field.className = 'pp-input pp-number';
        field.setAttribute('aria-label', texts.amount);
        how.className = 'pp-muted';

        function read() {
            const typed = fields.parse(field.value, true);
            const isUnreadable = Number.isNaN(typed);

            field.classList.toggle('pp-invalid', isUnreadable);
            if (!isUnreadable) {
                entries.setPart(part.row, part.payment, partsOf(page.results()).map((other) => other.row), typed);
                page.changed();
            }
            return !isUnreadable;
        }

        // while typing and when done, as for the fields of pp-fields.js
        field.addEventListener('input', read);
        field.addEventListener('change', function () {
            if (read()) {
                field.value = fields.plain(amount);
            }
        });

        const remove = page.button(texts.remove, function () {
            entries.remove(part.row, part.payment);
            page.changed();
        });
        line.append(page.words(page.nameOf(part.row)), field, page.data.currency, how, remove);

        return {
            id: part.payment + ' ' + part.row,
            element: line,
            show: function (now) {
                amount = now.amount;
                how.textContent = texts[now.how];
                field.classList.toggle('pp-entered', entries.amountOf(now.row, now.payment) !== undefined);
                // what is being typed stays as it is
                if (document.activeElement !== field) {
                    field.classList.remove('pp-invalid');
                    field.value = fields.plain(amount);
                }
            },
        };
    }

    function showParts(now) {
        const ids = now.map((part) => part.payment + ' ' + part.row).join();

        // the same ones stay in the page: one of their fields may be the one that is typed into
        if (ids !== lines.map((line) => line.id).join()) {
            lines = now.map(lineOf);
            parts.replaceChildren(...lines.map((line) => line.element));
        }
        now.forEach((part, index) => lines[index].show(part));
    }

    // ------------------------------------------------- what else it was for

    /** What it can have been for and is not assigned to yet: a Vorabpauschale, or a sale or an income. */
    function choicesOf(results) {
        const known = new Set(partsOf(results).map((part) => part.row));

        const rows = results.rows.filter((row) => row.isFund && !row.isPreliminary && row.lumpSum !== 0);
        const events = results.events.filter((event) => event.tax !== 0 || event.booked !== 0);

        // the latest year first
        return page.byAccount(rows.concat(events).filter((one) => !known.has(one.id)), (one) => one.portfolio)
            .sort((one, other) => other.year - one.year);
    }

    function optionOf(row) {
        const tax = row.tax === null ? page.data.missing : page.amount(row.tax);
        return new Option(page.joined([page.nameOf(row.id), tax, window.ppTaxStatus.statusText(row)]), row.id);
    }

    function groupOf(name, rows) {
        const group = document.createElement('optgroup');
        group.label = name;
        group.append(...rows.map(optionOf));
        return group;
    }

    function showChoices(results) {
        const chosen = choices.value;
        const rows = choicesOf(results);
        // interest has none, and neither has a payment to the tax office
        const isOwn = (row) => row.security !== null && row.security === shown.security;
        const others = rows.filter((row) => !isOwn(row));

        choices.replaceChildren(new Option(texts.choose, ''), ...[
            // those of the security it was booked for come first
            [page.data.names[shown.security], rows.filter(isOwn)],
            [texts.lumpSum, others.filter((row) => !page.isEvent(row.id))],
            [texts.events, others.filter((row) => page.isEvent(row.id))],
        ].filter((group) => group[1].length > 0).map((group) => groupOf(group[0], group[1])));
        choices.value = rows.some((row) => row.id === chosen) ? chosen : '';
    }

    window.ppTaxPaymentForm(form, 'choice', function (row, amount) {
        if (row === '') {
            return texts.nothingChosen;
        }
        // what it is assigned to already stays, also if that was done automatically
        entries.setPart(row, shown.id, partsOf(page.results()).map((part) => part.row).concat(row), amount);
        return '';
    });

    // -------------------------------------------------------------- window

    function show(results) {
        if (shown) {
            showParts(page.byAccount(partsOf(results), (part) => page.portfolioOf(part.row)));
            showChoices(results);
        }
    }
    page.show(show);

    return function (id) {
        shown = payments.get(id);

        values.replaceChildren(...page.keyValues(shown.details));
        page.inside(form, 'amount').value = '';
        page.inside(form, 'message').textContent = '';
        show(page.results());

        window.ppTaxWindows.open('payment');
    };
})();
