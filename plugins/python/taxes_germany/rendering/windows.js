/*
 * Fills the windows of windows.py and opens them; the one of a payment is
 * filled by payment_window.js:
 *
 *   window.ppTaxWindows.tranche(position, lot);     // their places in the data
 *   window.ppTaxWindows.pots(id);                   // of potsId() in entries.js
 *   window.ppTaxWindows.open('payment');
 */
window.ppTaxWindows = (function () {
    'use strict';

    const page = window.ppTaxPage;
    const data = page.data;
    const texts = page.texts;

    const AMOUNT = { decimals: 2 };
    const PRICE = { decimals: 4 };
    const CHANGE = { decimals: 2, withPlus: true };

    const payments = new Map(data.payments.map((payment) => [payment.id, payment]));

    function rowsOf(name) {
        return page.fields.rows(page.part(name).querySelector('table'));
    }

    const years = rowsOf('tranche-years');
    const history = rowsOf('tranche-history');
    const potSteps = rowsOf('pots-steps');
    const shareSteps = rowsOf('pots-share');

    function open(name) {
        document.querySelector('[data-tax-window="' + name + '"] pp-dialog').show();
    }

    function figure(value, how) {
        return { value: value, figure: how };
    }

    /** @param {Object<string, string>} values - by the name of their places; an empty one is not shown */
    function showValues(window, values) {
        const list = page.part(window);

        Object.keys(values).forEach(function (name) {
            const place = page.inside(list, name);
            const isEmpty = values[name] === '';

            place.textContent = values[name];
            place.parentElement.hidden = isEmpty;
            place.parentElement.previousElementSibling.hidden = isEmpty;
        });
    }

    /** With which payments the tax on a Vorabpauschale was paid: the reference of each, and how it came there. */
    function paidWith(parts) {
        return page.line([].concat(...parts.map((part) => [
            page.copyable(payments.get(part.payment).reference), texts[part.how],
        ])));
    }

    // ------------------------------------------------------------- tranche

    function tranche(position, number) {
        const held = data.positions[position];
        const lot = held.lots[number];
        const carried = page.results().positions[position].lots[number];
        const plain = (value) => page.fields.plain(value, 0);

        showValues('tranche-values', {
            security: data.names[held.security],
            portfolio: data.names[held.portfolio],
            acquired: lot.acquired,
            origin: lot.origin,
            shares: plain(lot.shares),
            price: lot.price,
            cost: lot.cost === null ? data.missing : page.fields.format(lot.cost, PRICE.decimals) + ' ' + data.currency,
            earlier: lot.earlier === 0 ? '' : page.fields.plain(lot.earlier) + ' ' + data.currency,
        });

        years.clear();
        carried.years.concat(carried.running || []).forEach(function (year) {
            const row = page.results().rows[year.row];
            years.add([
                String(row.year),
                data.names[row.portfolio],
                String(year.months),
                window.ppTaxStatus.receivedIn(row),
                figure(year.lumpSum, AMOUNT),
                window.ppTaxStatus.paidIn(row),
                figure(year.tax, AMOUNT),
                figure(year.paid, AMOUNT),
                figure(year.open, AMOUNT),
                row.payments.length === 0 ? texts.status[row.status] : paidWith(row.payments),
            ]);
        });

        history.clear();
        lot.history.forEach((line) => history.add(line));

        open('tranche');
    }

    // ------------------------------------------------- loss pots of a year

    /** Its date, what it is and its security. Losses from elsewhere have neither a date nor a security. */
    function eventOf(step) {
        if (step.kind === 'external') {
            return ['', texts.externalLosses, ''];
        }
        const one = data[{ lumpSum: 'rows', income: 'income', sale: 'sales' }[step.kind]][step.place];
        return [
            one.date, one.kind || texts.lumpSum, page.words(one.security === null ? '' : data.names[one.security]),
        ];
    }

    function pots(id) {
        const years = [].concat(...page.results().banks.map((bank) => bank.years));
        const whole = years.find((year) => year.shares.some((share) => share.id === id));
        const share = whole.shares.find((one) => one.id === id);
        // the pots after a step are those of all accounts in the tax return
        const isOfSeveral = whole.shares.length > 1;
        const left = (state) => [figure(state.company, AMOUNT), figure(state.other, AMOUNT)];

        showValues('pots-values', { bank: data.names[share.portfolio], year: String(share.year) });

        page.part('pots-steps').hidden = isOfSeveral;
        page.part('pots-share').hidden = !isOfSeveral;

        const lines = isOfSeveral ? shareSteps : potSteps;
        lines.clear();
        if (!isOfSeveral) {
            lines.add(['', texts.atStart, '', '', '', ''].concat(left(share.carried)));
        }
        // a Vorabpauschale of zero changes nothing
        share.steps.filter((step) => step.taxable !== 0).forEach((step) => lines.add(
            eventOf(step).concat([
                figure(step.taxable, AMOUNT),
                figure(step.change, CHANGE),
                figure(step.tax, AMOUNT),
            ], isOfSeveral ? [] : left(step))
        ));

        open('pots');
    }

    return { open: open, tranche: tranche, pots: pots };
})();
