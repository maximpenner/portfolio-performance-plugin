/*
 * The section "Deliveries and transfers" of the tab "Tranches": connects its
 * fields with the entries. They change how the transactions are booked, which
 * is done in Python: they count when the plugin is run again.
 */
(function () {
    'use strict';

    const page = window.ppTaxPage;
    const fields = page.fields;
    const entries = page.entries;

    /** What is picked for shares that were bought before their delivery. */
    const EARLIER = 'earlier';

    // ---------------------------------------------------------- deliveries

    page.all('select[data-tax-arrival]').forEach(function (list) {
        const delivery = list.dataset.taxArrival;
        const line = list.closest('tr');
        const day = page.inside(line, 'on');
        const cost = page.inside(line, 'cost');
        const lumpSums = page.inside(line, 'lump-sums');
        const kept = entries.deliveryOf(delivery);

        /** An amount that is typed in, null without one; the field is marked if it cannot be read. */
        function amountIn(field) {
            const typed = fields.parse(field.value);

            field.classList.toggle('pp-invalid', Number.isNaN(typed));
            return Number.isNaN(typed) ? null : typed;
        }

        /** @returns {object|null} as entries.js keeps it; null: nothing to keep, or not enough */
        function entry() {
            if (list.value !== EARLIER) {
                return list.value === '' ? null : { from: list.value };
            }

            const bought = { on: day.value };
            [['cost', amountIn(cost)], ['lumpSums', amountIn(lumpSums)]].forEach(function (named) {
                if (named[1] !== null) {
                    bought[named[0]] = named[1];
                }
            });
            return day.value === '' || !day.validity.valid ? null : bought;
        }

        function show() {
            const isEarlier = list.value === EARLIER;

            [day, cost, lumpSums].forEach(function (field) {
                field.disabled = !isEarlier;
            });
            // without the day the entry does not count
            day.classList.toggle('pp-invalid', isEarlier && entry() === null);
        }

        list.value = kept.from || (kept.on ? EARLIER : '');
        if (list.selectedIndex < 0) {
            // the delivery it came from is gone
            list.value = '';
        }
        day.value = kept.on || '';
        cost.value = typeof kept.cost === 'number' ? fields.plain(kept.cost) : '';
        lumpSums.value = typeof kept.lumpSums === 'number' ? fields.plain(kept.lumpSums) : '';
        show();

        function changed() {
            entries.setDelivery(delivery, entry());
            show();
            page.openAgain();
            page.changed();
        }

        list.addEventListener('change', changed);
        [day, cost, lumpSums].forEach((field) => field.addEventListener('input', changed));
    });

    // ----------------------------------------------------------- transfers

    page.all('input[data-tax-departure]').forEach(function (field) {
        const transfer = field.dataset.taxDeparture;
        const purchase = field.dataset.taxPurchase;

        fields.setting({
            field: field,
            standard: { value: null, text: '' },
            isValid: (shares) => shares >= 0 && shares <= Number(field.dataset.taxHeld),
            write: (shares) => fields.plain(shares, 0),
            load: () => entries.takenOf(transfer, purchase),
            store: (shares) => entries.setTaken(transfer, purchase, shares),
            changed: function () {
                page.openAgain();
                page.refresh();
            },
        });
    });

    page.all('button[data-tax-reset]').forEach(function (button) {
        button.addEventListener('click', function () {
            page.all('input[data-tax-departure="' + button.dataset.taxReset + '"]')
                .filter((field) => field.value !== '')
                .forEach((field) => page.type(field, ''));
        });
    });
})();
