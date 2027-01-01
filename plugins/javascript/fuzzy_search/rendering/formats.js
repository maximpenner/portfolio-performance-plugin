/*
 * Numbers and dates as the language of Portfolio Performance writes them.
 */
window.transactionFormats = (function () {
    'use strict';

    function of(locale) {
        const money = new Intl.NumberFormat(locale, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
        const shares = new Intl.NumberFormat(locale, { maximumFractionDigits: 8 });
        const whole = new Intl.NumberFormat(locale);
        const day = new Intl.DateTimeFormat(locale, { year: 'numeric', month: '2-digit', day: '2-digit' });
        const group = whole.formatToParts(1000000).find((part) => part.type === 'group');

        return {
            whole: (value) => whole.format(value),
            shares: (value) => shares.format(value),
            amount: (value, currency) => money.format(value) + ' ' + currency,
            /** "2024-02-01T09:30:00"; without the time of day if it is midnight */
            dateTime: function (text) {
                const [year, month, date, hour, minute] = text.split(/\D/).map(Number);
                const time = hour || minute ? ' ' + text.slice(11, 16) : '';
                return day.format(new Date(year, month - 1, date)) + time;
            },
            /** A figure without the marks between its thousands. */
            plain: (text) => (group ? text.split(group.value).join('') : text)
        };
    }

    return { of };
})();
