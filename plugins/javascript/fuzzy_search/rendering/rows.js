/*
 * A transaction as a row of the table: the texts of its cells, what they are
 * searched and sorted by, and the row in the page.
 *
 * "ppParse", "ppReferences" and "ppRender" are the code all JavaScript plugins
 * share, from plugins/shared/javascript.
 */
window.transactionRows = (function () {
    'use strict';

    // from plugins/shared/javascript/render/elements.js
    const element = ppRender.element;

    /**
     * The types of transactions in the order they are listed, with the names Portfolio Performance uses: one
     * for both sides of a transfer.
     */
    const TYPES = {
        PURCHASE: 'Buy',
        SALE: 'Sell',
        DIVIDEND: 'Dividend',
        INTEREST: 'Interest',
        INTEREST_CHARGE: 'Interest charge',
        DEPOSIT: 'Deposit',
        REMOVAL: 'Withdrawal',
        FEE: 'Fees',
        FEE_REFUND: 'Fees refund',
        TAX: 'Taxes',
        TAX_REFUND: 'Tax refund',
        CASH_TRANSFER: 'Cash transfer',
        SECURITY_TRANSFER: 'Securities transfer',
        INBOUND_DELIVERY: 'Delivery (inbound)',
        OUTBOUND_DELIVERY: 'Delivery (outbound)'
    };

    /**
     * The note stands before the columns that are seldom looked at: it is what is
     * searched most. isSummed: the column has a figure in every row, so that its
     * sum is the one of all of them; the other figures are missing in some rows.
     */
    const COLUMNS = [
        { label: 'Date' },
        { label: 'Type' },
        { label: 'Security' },
        { label: 'Shares', numeric: true },
        { label: 'Amount', numeric: true, isSummed: true },
        { label: 'Note' },
        { label: 'Fees', numeric: true },
        { label: 'Taxes', numeric: true },
        { label: 'Securities account' },
        { label: 'Cash account' },
        { label: 'Source' },
        // the last one: transactionSearch.finderOf() leaves it out by its number
        { label: 'Reference', isCode: true }
    ];

    /** Between the two accounts of a transfer, and between what was sent and what arrived. */
    const TO = ' \u2192 ';

    /** The name of a security or an account; empty if there is none, or if the file has none for it. */
    const nameOf = (item) => (item && item.name) || '';

    /** The name of an account; of both, with an arrow between them, if the transaction leads to another one. */
    function route(source, target) {
        if (source && target)
            return nameOf(source) + TO + nameOf(target);
        return nameOf(source);
    }

    /** The fees or the taxes contained in the amount of a transaction. */
    function sumOf(transaction, type) {
        return (transaction.units || [])
            .filter((unit) => unit.type === type)
            .reduce((sum, unit) => sum + unit.amount.amount, 0);
    }

    /**
     * @param {string} reference the code that stands for the transaction
     * @returns {Array<string|[string, string|number]>} the cells in the order
     *          of COLUMNS: the text, and for a date or a figure also what it
     *          is sorted by
     */
    function textsOf(transaction, reference, formats) {
        const currency = transaction.currency;
        const arrived = transaction.targetAmount;
        const fees = sumOf(transaction, 'FEE');
        const taxes = sumOf(transaction, 'TAX');

        let amount = formats.amount(transaction.amount, currency);
        if (arrived && (arrived.amount !== transaction.amount || arrived.currency !== currency))
            amount += TO + formats.amount(arrived.amount, arrived.currency);

        return [
            transaction.dateTime ? [formats.dateTime(transaction.dateTime), transaction.dateTime] : '',
            TYPES[transaction.type] || transaction.type,
            nameOf(transaction.security),
            transaction.shares ? [formats.shares(transaction.shares), transaction.shares] : '',
            [amount, transaction.amount],
            transaction.note || '',
            fees ? [formats.amount(fees, currency), fees] : '',
            taxes ? [formats.amount(taxes, currency), taxes] : '',
            route(transaction.portfolio, transaction.targetPortfolio),
            route(transaction.account, transaction.targetAccount),
            transaction.source || '',
            reference
        ];
    }

    /**
     * @returns {Array<{dateTime: string, type: string, currency: string, cells: object[]}>}
     *          one row per transaction, the newest first; dateTime is empty if
     *          the file has none
     */
    function of(input, formats) {
        // with the security and the accounts as objects instead of their uuid
        const transactions = ppParse.transactions(input);
        const references = ppReferences.codesOf(transactions);

        return transactions
            .map((transaction, index) => ({ transaction: transaction, reference: references[index] }))
            .sort((a, b) => (b.transaction.dateTime || '').localeCompare(a.transaction.dateTime || ''))
            .map((entry) => ({
                dateTime: entry.transaction.dateTime || '',
                type: entry.transaction.type,
                currency: entry.transaction.currency,
                cells: textsOf(entry.transaction, entry.reference, formats).map((content, index) => {
                    const text = Array.isArray(content) ? content[0] : content;
                    const folded = transactionSearch.fold(text);
                    const cell = { text: text, folded: folded, sort: Array.isArray(content) ? content[1] : folded };

                    if (COLUMNS[index].numeric)
                        cell.plain = formats.plain(folded);
                    if (COLUMNS[index].isCode)
                        cell.isCode = true;
                    return cell;
                })
            }));
    }

    /** A cell with the matches in it marked. */
    function cellNode(cell, column, ranges) {
        const parts = [];
        let done = 0;

        for (const [start, end] of ranges.sort((a, b) => a[0] - b[0])) {
            // a match inside the one before it is marked already
            if (end <= done)
                continue;
            const from = Math.max(start, done);
            parts.push(cell.text.slice(done, from));
            parts.push(element('mark', 'fuzzy-search-match', cell.text.slice(from, end)));
            done = end;
        }
        parts.push(cell.text.slice(done));

        return element('td', column.numeric ? 'pp-number' : '', column.isCode ? ppRender.copyText(parts) : parts);
    }

    /** @param {{row: object, places: Array}} match from transactionSearch.search() */
    function node(match) {
        return element('tr', '', match.row.cells.map((cell, index) => cellNode(cell, COLUMNS[index],
            match.places.filter((place) => place[0] === index).map((place) => [place[1], place[2]]))));
    }

    return { COLUMNS, TYPES, of, node };
})();
