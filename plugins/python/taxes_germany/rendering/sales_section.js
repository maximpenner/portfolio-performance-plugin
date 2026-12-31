/*
 * The part "Owed and paid: sales and income" of the tab "Tax Payments": the tax
 * that is owed for each of them, which can be entered, and what was paid. The
 * lines are made in sales_section.py, for every bank. Two are only there for a bank
 * abroad, and hidden for one in Germany: those of its income, and the last one,
 * with what was paid for all of it with the tax return.
 */
(function () {
    'use strict';

    const page = window.ppTaxPage;
    const data = page.data;
    const fields = page.fields;
    const entries = page.entries;
    const paidLines = window.ppTaxPaidLines;

    // what is said of a bank abroad: the first one that holds for one of its lines
    const STATUSES = ['pending', 'differs', 'unknown', 'refund', 'paid', 'nothing'];

    /** The events of the results by their id. */
    let events = new Map();
    page.show(function (results) {
        events = new Map(results.events.map((event) => [event.id, event]));
    });

    /** The line of a sale, or of a dividend or interest. */
    function eventLine(place) {
        const id = place.dataset.taxEvent;
        const line = place.closest('tr');
        const owed = page.inside(line, 'owed');

        fields.setting({
            field: owed,
            // the calculated one is written into the empty field
            standard: { value: null, text: '' },
            // below zero: it comes back
            isValid: () => true,
            write: fields.plain,
            load: () => entries.owedOf(id),
            store: (amount) => entries.setOwed(id, amount),
            changed: page.refresh,
        });
        paidLines.connect(line, function () {
            const event = events.get(id);
            return event ? { rows: [event], open: event.open } : { rows: [], open: null };
        });

        return {
            element: line,
            write: function () {
                const event = events.get(id);

                if (event) {
                    owed.placeholder = event.calculated === null ? data.missing : fields.format(event.calculated, 2);
                    owed.classList.toggle('pp-entered', event.isEntered);
                    paidLines.writeSources(line, event.paidFrom, event.booked, true);
                }
                return event !== undefined;
            },
        };
    }

    /** The last line of a bank abroad: all it has in the tax return. A payment for it is split over the lines above. */
    function returnLine(place) {
        const name = place.dataset.taxReturn;
        const line = place.closest('tr');
        const status = page.inside(line, 'status');
        const eventsOf = (results) => results.events.filter(
            (event) => event.isAbroad && entries.eventsId(entries.potsId(event.year, event.portfolio)) === name
        );

        paidLines.connect(line, function (results) {
            const total = results.eventAccounts[name];
            return { rows: eventsOf(results), open: total ? total.open : null };
        });

        return {
            element: line,
            write: function (results) {
                const own = eventsOf(results);

                if (own.length > 0) {
                    const first = STATUSES.find((one) => own.some((event) => event.status === one));
                    window.ppTaxStatus.write(status, own.find((event) => event.status === first));
                    paidLines.writeSources(line, results.eventAccounts[name].paidFrom);
                }
                return own.length > 0;
            },
        };
    }

    const lines = page.all('[data-tax-event]').map(eventLine);
    paidLines.showLines('sales', lines.concat(page.all('[data-tax-return]').map(returnLine)));
})();
