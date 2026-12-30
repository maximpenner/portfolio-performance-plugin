/*
 * Plugin "search_transactions": a search over every cell of every transaction.
 *
 * What is typed into the field is searched while it is typed. Every word must
 * occur in a transaction, in any column. Two filters leave only the transactions
 * of a period and of some types, and the amounts of what was found are added up.
 *
 * Portfolio Performance runs this file inside the page it shows, after the
 * other files of this folder. Each of them offers one object:
 *
 * 1. calculating/   "transactionSearch", "transactionPeriod",
 *                   "transactionTypes" and "transactionSorting": which rows
 *                   match, which of them are in a period and of some types,
 *                   and in which order; "transactionSums": what they add up to
 * 2. rendering/     "transactionFormats", "transactionRows" and
 *                   "transactionPage": the texts, the rows and the page
 *
 * The input is the global "ppInput"; the body of the page is empty and is
 * filled here.
 */
(function () {
    'use strict';

    const formats = transactionFormats.of(ppInput.gui.locale);
    const rows = transactionRows.of(ppInput, formats);
    transactionPage.render(rows, {
        types: transactionTypes.typesOf(rows, Object.keys(transactionRows.TYPES)),
        currencies: transactionSums.currenciesOf(rows, ppInput.file.baseCurrency)
    }, formats);
})();
