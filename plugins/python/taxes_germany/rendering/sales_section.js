/*
 * The part "Owed and paid: sales and income" of the tab "Tax Payments": the tax
 * that is owed for each of them, which can be entered, and what was paid. The
 * lines are made in sales_section.py, for every bank; those of the income of a
 * bank in Germany are hidden, because it is only listed for a bank abroad.
 */
(function () {
    'use strict';

    const page = window.ppTaxPage;
    const data = page.data;
    const fields = page.fields;
    const entries = page.entries;
    const paidLines = window.ppTaxPaidLines;

    // what is said of a tax return: the first one that holds for one of its lines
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

    /** The last line of a year: all that is in one tax return. A payment for it is split over the lines above. */
    function returnLine(place) {
        const year = Number(place.dataset.taxReturn);
        const line = place.closest('tr');
        const status = page.inside(line, 'status');
        const eventsOf = (results) => results.events.filter((event) => event.isAbroad && event.year === year);

        paidLines.connect(line, function (results) {
            const total = results.returns[entries.returnId(year)];
            return { rows: eventsOf(results), open: total ? total.open : null };
        });

        return {
            element: line,
            write: function (results) {
                const own = eventsOf(results);

                if (own.length > 0) {
                    const name = STATUSES.find((one) => own.some((event) => event.status === one));
                    window.ppTaxStatus.write(status, own.find((event) => event.status === name));
                    paidLines.writeSources(line, results.returns[entries.returnId(year)].paidFrom);
                }
                return own.length > 0;
            },
        };
    }

    const lines = page.all('[data-tax-event]').map(eventLine);
    paidLines.showLines('sales', lines.concat(page.all('[data-tax-return]').map(returnLine)));
})();
