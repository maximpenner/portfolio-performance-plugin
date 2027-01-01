/*
 * The part "Owed and paid" of the tab "Taxable Events": what the losses and the
 * exemption order cover of each line, which can be entered; the tax on the
 * rest; and what was paid. The lines are made in owed_section.py. The last one of a securities account is for all
 * of it: with a bank abroad that is what the tax return has of it.
 */
(function () {
    'use strict';

    const page = window.ppTaxPage;
    const data = page.data;
    const texts = page.texts;
    const fields = page.fields;
    const entries = page.entries;
    const paidLines = window.ppTaxPaidLines;

    // what is said of a securities account as a whole: the first one that holds for one of its lines
    const STATUSES = [
        'open', 'pending', 'differs', 'unknown', 'later', 'refund', 'paid', 'zero', 'nothing', 'running', 'noFund',
    ];

    /** What is taxed, by its id: each Vorabpauschale that is listed, and the events. */
    let taxed = new Map();
    page.show(function (results) {
        taxed = new Map(results.rows.filter((row) => row.isListed).concat(results.events).map((one) => [one.id, one]));
    });

    /**
     * A field whose empty place shows what is calculated: that counts until something is entered.
     *
     * @param {function(number): boolean} isValid - what can be entered
     */
    function setUp(field, isValid, load, store) {
        fields.setting({
            field: field,
            standard: { value: null, text: '' },
            isValid: isValid,
            write: fields.plain,
            load: load,
            store: store,
            changed: page.refresh,
        });
    }

    /** What stands in the empty field. */
    function calculated(amount) {
        return amount === null ? data.missing : fields.format(amount, 2);
    }

    /** The line of a Vorabpauschale, a sale, a dividend or interest, or of the losses from elsewhere. */
    function taxedLine(place) {
        const id = place.dataset.taxOwed;
        const line = place.closest('tr');
        // losses from elsewhere have neither: nothing covers a loss
        const losses = page.inside(line, 'losses');
        const order = page.inside(line, 'order');
        const isNotNegative = (amount) => amount >= 0;

        if (losses) {
            setUp(losses, isNotNegative, () => entries.lossesOf(id), (amount) => entries.setLosses(id, amount));
            setUp(order, isNotNegative, () => entries.orderOf(id), (amount) => entries.setOrder(id, amount));
        }
        paidLines.connect(line, function () {
            const one = taxed.get(id);
            return one ? { rows: [one], open: one.open } : { rows: [], open: null };
        });

        return {
            element: line,
            write: function () {
                const one = taxed.get(id);

                if (one && losses) {
                    const isEntered = entries.lossesOf(id) !== undefined;

                    losses.placeholder = calculated(one.losses);
                    // only of a gain; an entry that counts no longer can still be taken out
                    losses.disabled = !(one.taxable > 0) && !isEntered;
                    order.placeholder = calculated(one.exempted);
                }
                if (one) {
                    paidLines.writeSources(line, one.paidFrom, one.booked, true);
                }
                return one !== undefined;
            },
        };
    }

    /** The last line of a securities account in a year. A payment for it is split over the lines above. */
    function totalLine(place) {
        const name = place.dataset.taxTotal;
        // "events/<year>/<securities account>", see eventsId() in entries.js
        const [, year, portfolio] = name.split('/');
        const line = place.closest('tr');
        const status = page.inside(line, 'status');
        const ownOf = () => Array.from(taxed.values()).filter(
            (one) => entries.eventsId(entries.potsId(one.taxedIn, one.portfolio)) === name
        );

        paidLines.connect(line, function (results) {
            const total = results.taxedAccounts[name];
            // no tax is owed for losses from elsewhere, so no payment is for them
            return { rows: ownOf().filter((one) => one.kind !== 'external'), open: total ? total.open : null };
        });

        return {
            element: line,
            write: function (results) {
                const own = ownOf();

                if (own.length > 0) {
                    const first = STATUSES.find((one) => own.some((item) => item.status === one));

                    place.textContent = entries.isAbroad(portfolio)
                        ? page.fill(texts.totalOfReturn, { year: year }) : texts.total;
                    const total = results.taxedAccounts[name];

                    window.ppTaxStatus.write(status, own.find((item) => item.status === first));
                    paidLines.writeSources(line, total.paidFrom);
                }
                return own.length > 0;
            },
        };
    }

    const lines = page.all('[data-tax-owed]').map(taxedLine);
    paidLines.showLines('owed', lines.concat(page.all('[data-tax-total]').map(totalLine)));
})();
