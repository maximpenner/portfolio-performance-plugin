/*
 * When a virtual gain is made, when the tax on it is paid and how it stands: the
 * same wherever it is shown. The places are made in figures.py. "entry" is a row
 * of results.js, or the total of a securities account in a year:
 *
 *   window.ppTaxStatus.receivedIn(entry);    // "January 2025"
 *   window.ppTaxStatus.paidIn(entry);        // "2026"
 *   window.ppTaxStatus.dueText(entry);       // "Tax is paid in 2026, with the tax return for 2025"
 *
 * This depends on where the bank is, and not on how much is owed. How the tax
 * stands is also said of a sale, a dividend or interest, an event of results.js:
 *
 *   window.ppTaxStatus.statusText(entry);    // "pending: tax return"
 *   window.ppTaxStatus.write(place, entry);  // the same into a place, marked if it needs attention
 */
window.ppTaxStatus = (function () {
    'use strict';

    const page = window.ppTaxPage;
    const texts = page.texts;

    const statuses = page.all('[data-tax-status]');
    const counts = page.all('[data-tax-attention]');
    const gains = page.all('[data-tax-received-in]');
    const taxes = page.all('[data-tax-paid-in]');
    const sentences = page.all('[data-tax-due]');

    /** The text with the years of the entry, or what stands in its place without a virtual gain. */
    function written(entry, text, nothing) {
        return !entry.hasGain ? nothing : page.fill(text, {
            receivedIn: entry.receivedIn, returnPaidIn: entry.returnPaidIn,
        });
    }

    function receivedIn(entry) {
        return written(entry, texts.january, page.data.missing);
    }

    function paidIn(entry) {
        return written(entry, entry.isAbroad ? '{returnPaidIn}' : texts.january, page.data.missing);
    }

    /** Empty without a virtual gain. */
    function dueText(entry) {
        return written(entry, entry.isAbroad ? texts.dueAbroad : texts.dueInGermany, '');
    }

    function statusText(entry) {
        return texts.status[entry.status];
    }

    function write(place, entry) {
        place.textContent = statusText(entry);
        place.classList.toggle('tax-to-check', entry.needsAttention);
    }

    page.show(function (results) {
        const rows = new Map(results.rows.concat(results.events).map((row) => [row.id, row]));
        const totals = Object.assign(
            {}, results.years, results.accounts, results.taxedYears, results.taxedAccounts
        );
        // a year or a securities account has no total if nothing of it is listed
        const entryOf = (name) => rows.get(name) || totals[name] || {};

        statuses.forEach(function (place) {
            // external losses have a line only in the years they are entered for
            if (rows.has(place.dataset.taxStatus)) {
                write(place, rows.get(place.dataset.taxStatus));
            }
        });

        counts.forEach(function (place) {
            const count = entryOf(place.dataset.taxAttention).attention;
            page.say(place, !count ? '' : page.fill(texts.toCheck, { count: count }));
        });

        gains.forEach((place) => { place.textContent = receivedIn(entryOf(place.dataset.taxReceivedIn)); });
        taxes.forEach((place) => { place.textContent = paidIn(entryOf(place.dataset.taxPaidIn)); });
        sentences.forEach((place) => { place.textContent = dueText(entryOf(place.dataset.taxDue)); });
    });

    return { receivedIn: receivedIn, paidIn: paidIn, dueText: dueText, statusText: statusText, write: write };
})();
