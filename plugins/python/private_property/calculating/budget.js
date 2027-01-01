/*
 * How expensive a property to live in may be: what is left of the income of
 * a month pays a loan, and the loan and the equity pay the purchase price and
 * the costs of the purchase. Every figure depends on what is entered in the
 * page, so all of the calculation runs in the page.
 *
 * Only figures in, figures out: nothing here knows the page. Nothing is
 * rounded either; that is done where a figure is written.
 *
 * What is entered arrives as it stands in the fields, a rate in percent. A
 * rate that is handed back is a fraction: 0.03 for 3 %.
 */
window.ppPrivateProperty = (function () {
    'use strict';

    const PERCENT = 100;
    const MONTHS_PER_YEAR = 12;
    // a common rule: the payment for the loan takes no more of the net income than this
    const LARGEST_SHARE_OF_INCOME = 0.35;
    // the loan is followed no longer than this
    const MOST_YEARS = 60;
    // what is left of a debt after its last payment, from the rounding of the computer
    const NOTHING = 1e-6;

    // the chart of the borrowing rates: from the first rate in steps, at least to the last one, all in percent
    const FIRST_RATE = 0.5;
    const RATE_STEP = 0.25;
    const LAST_RATE = 8;

    function sumOf(rows, name) {
        return rows.reduce(function (sum, row) {
            return sum + row[name];
        }, 0);
    }

    /**
     * The loan that a payment can carry: the payments of a year are the interest and the repayment of the first year.
     *
     * @param {number} payment - per month
     * @param {number} rate - the interest per year, in percent
     * @param {number} repayment - what is paid back in the first year, in percent of the loan
     */
    function loanFor(payment, rate, repayment) {
        return payment * MONTHS_PER_YEAR / ((rate + repayment) / PERCENT);
    }

    /** The purchase price that a loan and the equity pay, with the costs of the purchase in percent of the price. */
    function priceFor(loan, equity, costs) {
        return (loan + equity) / (1 + costs / PERCENT);
    }

    /**
     * The loan year by year, with a payment every month, until it is paid back or MOST_YEARS are over. It also ends
     * with the first year after the first rate in which nothing is paid back: from then on the debt does not fall.
     *
     * @param {number} amount - what is borrowed
     * @param {number} payment - per month; the last one is only what is left
     * @param {number} years - how long the first rate holds
     * @param {number} rate - the interest per year in that time, in percent
     * @param {number} laterRate - the interest per year after it, in percent
     * @returns {Array<{year: number, rate: number, debt: number, interest: number, repayment: number,
     *        remaining: number, months: number}>} for each year its number, its rate as a fraction, the debt at
     *        its start and at its end, what is paid in it, and in how many of its months something is paid
     */
    function yearsOf(amount, payment, years, rate, laterRate) {
        const plan = [];
        let debt = amount;

        for (let year = 1; year <= MOST_YEARS && debt > NOTHING; year++) {
            const yearly = (year <= years ? rate : laterRate) / PERCENT;
            const paid = { year: year, rate: yearly, debt: debt, interest: 0, repayment: 0, remaining: 0, months: 0 };

            for (let month = 0; month < MONTHS_PER_YEAR && debt > NOTHING; month++) {
                const interest = debt * yearly / MONTHS_PER_YEAR;
                // below zero if the payment does not cover the interest: the debt grows
                const repaid = Math.min(payment - interest, debt);

                paid.interest += interest;
                paid.repayment += repaid;
                paid.months += 1;
                debt -= repaid;
            }
            paid.remaining = debt > NOTHING ? debt : 0;
            plan.push(paid);

            if (year > years && !(paid.repayment > 0)) {
                break;
            }
        }
        return plan;
    }

    /**
     * @param {{income: number, living: number, running: number, equity: number, transferTax: number,
     *        notary: number, agent: number, rate: number, repayment: number, years: number,
     *        laterRate: number}} entries - as the fields of the page name them
     * @returns {{figures: object, sums: object, tables: {years: Array<object>}, charts: object,
     *        notices: Array<string>}|null} the key figures, the sums of all years of the loan, each of
     *        these years, the figures of each chart and the names of the notices that apply. null if
     *        neither a loan nor equity pays anything, or if the loan would cost nothing
     */
    function budgetOf(entries) {
        if (!(entries.rate + entries.repayment > 0) || !(entries.years >= 1)) {
            return null;
        }

        // what is left for the bank each month
        const left = entries.income - entries.living - entries.running;
        const payment = Math.max(left, 0);
        const costs = entries.transferTax + entries.notary + entries.agent;

        const loan = loanFor(payment, entries.rate, entries.repayment);
        const price = priceFor(loan, entries.equity, costs);
        if (!(price > 0)) {
            return null;
        }

        const years = yearsOf(loan, payment, entries.years, entries.rate, entries.laterRate);
        const fixed = years.slice(0, entries.years);
        const last = years[years.length - 1];
        const isPaidBack = years.length === 0 || last.remaining === 0;
        const months = sumOf(years, 'months');

        const purchaseCosts = price * costs / PERCENT;
        const firstInterest = loan * entries.rate / PERCENT / MONTHS_PER_YEAR;

        // the purchase price for other borrowing rates, the rest as entered
        const rates = [];
        const lastRate = Math.max(LAST_RATE, Math.ceil(entries.rate) + 1);
        for (let step = 0; FIRST_RATE + step * RATE_STEP <= lastRate; step++) {
            rates.push(FIRST_RATE + step * RATE_STEP);
        }

        const notices = [];
        if (!(left > 0)) {
            notices.push('nothing-left');
        }
        if (payment > entries.income * LARGEST_SHARE_OF_INCOME) {
            notices.push('large-share');
        }
        if (entries.equity < purchaseCosts) {
            notices.push('equity-below-costs');
        }
        if (!isPaidBack) {
            notices.push('not-paid-back');
        }

        function column(rows, name) {
            return rows.map(function (row) {
                return row[name];
            });
        }

        // what was paid as interest up to the end of each year
        let interestSoFar = 0;
        const interestUntil = years.map(function (row) {
            interestSoFar += row.interest;
            return interestSoFar;
        });

        return {
            figures: {
                income: entries.income,
                living: entries.living,
                running: entries.running,
                payment: payment,
                paymentPerYear: payment * MONTHS_PER_YEAR,
                // what a year of the loan costs at its start, and the costs of the purchase, as fractions
                loanRate: (entries.rate + entries.repayment) / PERCENT,
                costsRate: costs / PERCENT,
                paymentShare: entries.income > 0 ? payment / entries.income : null,
                loan: loan,
                equity: entries.equity,
                budget: loan + entries.equity,
                price: price,
                purchaseCosts: purchaseCosts,
                transferTax: price * entries.transferTax / PERCENT,
                notary: price * entries.notary / PERCENT,
                agent: price * entries.agent / PERCENT,
                equityShare: entries.equity / price,
                loanShare: loan / price,
                firstInterest: firstInterest,
                firstRepayment: payment - firstInterest,
                remainingDebt: fixed.length > 0 ? fixed[fixed.length - 1].remaining : 0,
                remainingShare: loan > 0 && fixed.length > 0 ? fixed[fixed.length - 1].remaining / loan : null,
                interestWhileFixed: sumOf(fixed, 'interest'),
                paidBackAfter: isPaidBack && loan > 0 ? months / MONTHS_PER_YEAR : null,
                interestOfAllYears: isPaidBack ? interestSoFar : null,
            },
            sums: {
                interest: interestSoFar,
                repayment: sumOf(years, 'repayment'),
            },
            tables: { years: years },
            // each with what stands along its axis, or null for what the page says there, and the figures of its
            // series in the order of the page
            charts: {
                month: {
                    categories: null,
                    series: [[entries.living, entries.running, firstInterest, payment - firstInterest]],
                },
                // two bars: where the money comes from, and what it pays for
                purchase: {
                    categories: null,
                    series: [
                        [entries.equity, 0],
                        [loan, 0],
                        [0, price],
                        [0, price * entries.transferTax / PERCENT],
                        [0, price * entries.notary / PERCENT],
                        [0, price * entries.agent / PERCENT],
                    ],
                },
                // from the day of the loan to the end of each year
                loan: {
                    categories: [0].concat(column(years, 'year')),
                    series: [[loan].concat(column(years, 'remaining')), [0].concat(interestUntil)],
                },
                rates: {
                    categories: rates,
                    series: [
                        rates.map(function (rate) {
                            return priceFor(loanFor(payment, rate, entries.repayment), entries.equity, costs);
                        }),
                        rates.map(function () {
                            return price;
                        }),
                    ],
                },
            },
            notices: notices,
        };
    }

    return {
        loanFor: loanFor,
        priceFor: priceFor,
        yearsOf: yearsOf,
        budgetOf: budgetOf,
    };
})();
