/*
 * The tab "Checks": lists what checks.js found, each finding with the tabs it
 * refers to, and says at the top of each of these tabs how many findings name
 * it. What the booking was checked for stands in the page already.
 */
(function () {
    'use strict';

    const page = window.ppTaxPage;
    const data = page.data;
    const texts = page.texts;

    const forget = page.part('forget');
    const lines = page.fields.rows(page.part('findings').querySelector('table'));
    // at the top of a tab: made by attention() in figures.py
    const notices = page.all('[data-tax-notice="attention"]');

    /** The names of the tabs a finding refers to. */
    function tabsOf(finding) {
        return texts.findingTabs[finding.kind];
    }

    /** The same in words: a name is not broken into two lines. */
    function tabNamesOf(finding) {
        return page.words(tabsOf(finding).map((tab) => tab.replace(/ /g, '\u00a0')).join(', '));
    }

    /** What a finding is about, in words. */
    function aboutOf(finding) {
        if (finding.payment !== undefined) {
            const payment = data.payments[finding.payment];
            const name = page.joined([payment.date, payment.kind, payment.subject, payment.money]);
            return page.line([page.words(name), page.copyable(payment.reference)]);
        }

        if (finding.row !== undefined) {
            return page.words(page.nameOf(data.rows[finding.row].id));
        }

        // a bank in a year; the exemption order of all those abroad is one
        if (finding.amount !== undefined) {
            const bank = finding.portfolio === null ? texts.banksAbroad : data.names[finding.portfolio];
            return page.words(page.joined([String(finding.year), bank]));
        }

        const place = finding.position !== undefined ? data.positions[finding.position]
            : finding.sale !== undefined ? data.sales[finding.sale]
                : finding.arrival !== undefined ? data.arrivals[finding.arrival] : null;

        return place === null ? '' : page.words(page.joined([
            place.date || '', data.names[place.security], data.names[place.portfolio],
        ]));
    }

    /** The figures the texts can name. */
    function valuesOf(finding, results) {
        const row = finding.row === undefined ? null : results.rows[finding.row];
        const payment = finding.payment === undefined ? null : data.payments[finding.payment];
        const assigned = payment && results.payments[payment.id];
        const said = payment && page.entries.readingOf(payment.id);

        return {
            tax: row ? page.amount(row.tax || 0) : '',
            paid: row ? page.amount(row.paid) : '',
            due: row ? window.ppTaxStatus.dueText(row) : '',
            left: assigned ? page.amount(-assigned.left) : '',
            year: finding.year || (said ? said.year : ''),
            count: finding.count || '',
            amount: finding.amount === undefined ? '' : page.amount(finding.amount),
        };
    }

    /** Those about a Vorabpauschale come first: by year, and in a year in the order of the accounts. */
    function inOrder(findings) {
        const rowOf = (finding) => data.rows[finding.row];
        const ofRows = findings.filter((finding) => finding.row !== undefined);

        return page.byAccount(ofRows, (finding) => rowOf(finding).portfolio)
            .sort((one, other) => rowOf(one).year - rowOf(other).year)
            .concat(findings.filter((finding) => finding.row === undefined));
    }

    page.show(function (results) {
        page.list('findings', results.findings.length > 0);
        forget.hidden = !results.findings.some((finding) => finding.kind === 'gone');

        lines.clear();
        inOrder(results.findings).forEach(function (finding) {
            const values = valuesOf(finding, results);
            const written = texts.findings[finding.kind].map((text) => page.fill(text, values));

            lines.add([page.words(written[0]), aboutOf(finding), tabNamesOf(finding), page.words(written[1])]);
        });

        notices.forEach(function (notice) {
            const tab = notice.dataset.taxTab;
            const count = results.findings.filter((finding) => tabsOf(finding).includes(tab)).length;
            const text = count === 1 ? texts.attention.one : texts.attention.several;

            page.say(notice, count === 0 ? '' : page.fill(text, { count: count }));
        });
    });

    forget.addEventListener('click', function () {
        page.entries.forgetGone();
        page.changed();
    });
})();
