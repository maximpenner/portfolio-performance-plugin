/*
 * How expensive a property to live in should be at most, if it is to be free
 * of debt after some years. Three rules of thumb each give a highest price,
 * and the lowest of them counts: one for what is left of the income of a
 * month, one for the income itself and one for the equity. The loan and the
 * equity pay the purchase price and the costs of the purchase. Every figure
 * depends on what is entered in the page, so all of the calculation runs in
 * the page.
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
    // rule of thumb: the payment for the loan takes no more of the net income than this
    const LARGEST_SHARE_OF_INCOME = 0.35;
    // what is left of an amount from the rounding of the computer
    const NOTHING = 1e-6;

    function sumOf(rows, name) {
        return rows.reduce(function (sum, row) {
            return sum + row[name];
        }, 0);
    }

    /**
     * What payments of 1 at the end of each month are worth before the first of them, if the rate stays.
     *
     * @param {number} months - how many payments there are
     * @param {number} rate - the interest per year, in percent
     */
    function worthOf(months, rate) {
        const monthly = rate / PERCENT / MONTHS_PER_YEAR;
        return monthly === 0 ? months : (1 - Math.pow(1 + monthly, -months)) / monthly;
    }

    /**
     * The debt that the same payment every month just pays back in the time that is left. At the start this is the
     * loan, and after each payment what remains of it.
     *
     * @param {{payment: number, years: number, fixedYears: number, rate: number, laterRate: number}} loan - the
     *        payment per month, after how many years the last one is made, how many years the first rate holds, and
     *        the two rates per year, in percent
     * @param {number} paid - how many payments were made already
     */
    function debtOf(loan, paid) {
        const fixed = Math.min(loan.fixedYears, loan.years) * MONTHS_PER_YEAR;
        const atFirstRate = Math.max(fixed - paid, 0);
        const atLaterRate = loan.years * MONTHS_PER_YEAR - Math.max(fixed, paid);
        const monthly = loan.rate / PERCENT / MONTHS_PER_YEAR;

        return loan.payment * (worthOf(atFirstRate, loan.rate)
            + worthOf(atLaterRate, loan.laterRate) * Math.pow(1 + monthly, -atFirstRate));
    }

    /** The purchase price that a loan and the equity pay, with the costs of the purchase in percent of the price. */
    function priceFor(loan, equity, costs) {
        return (loan + equity) / (1 + costs / PERCENT);
    }

    /**
     * The highest price by each of the rules of thumb, and which of them counts.
     *
     * @param {object} entries - as budgetOf() takes them
     * @returns {{left: number, prices: {budget: number, income: number, equity: (number|null)}, limit: string,
     *        price: number, payment: number, loan: number}} what is left of a month for a payment, the price by each
     *        rule (null if the purchase costs nothing beside the price, so that the equity sets no limit), the name
     *        of the rule with the lowest one, and the price, the payment per month and the loan that follow from it
     */
    function limitsOf(entries) {
        const costs = entries.transferTax + entries.notary + entries.agent;
        const left = Math.max(entries.income - entries.living - entries.running, 0);
        const incomePayment = entries.income * LARGEST_SHARE_OF_INCOME;

        // the loan that a payment of 1 per month pays back in time
        const perPayment = debtOf({
            payment: 1,
            years: entries.debtFree,
            fixedYears: entries.years,
            rate: entries.rate,
            laterRate: entries.laterRate,
        }, 0);

        const prices = {
            budget: priceFor(left * perPayment, entries.equity, costs),
            income: priceFor(incomePayment * perPayment, entries.equity, costs),
            // the equity pays at least the costs of the purchase
            equity: costs > 0 ? entries.equity / (costs / PERCENT) : null,
        };

        let limit = prices.income < prices.budget ? 'income' : 'budget';
        if (prices.equity !== null && prices.equity < prices[limit]) {
            limit = 'equity';
        }
        // where the equity sets the limit, it pays just the costs, and the loan all of the price
        const payment = limit === 'equity' ? prices.equity / perPayment : Math.min(left, incomePayment);

        return {
            left: left,
            prices: prices,
            limit: limit,
            price: prices[limit],
            payment: payment,
            loan: payment * perPayment,
        };
    }

    /**
     * The loan year by year until the last payment. Without a payment there is no loan and no year.
     *
     * @param {object} loan - as debtOf() takes it
     * @returns {Array<{year: number, rate: number, debt: number, interest: number, repayment: number,
     *        remaining: number}>} for each year its number, its rate as a fraction, the debt at its start and at its
     *        end, and what is paid in it
     */
    function yearsOf(loan) {
        const plan = [];

        for (let year = 1; loan.payment > 0 && year <= loan.years; year++) {
            const debt = debtOf(loan, (year - 1) * MONTHS_PER_YEAR);
            const remaining = debtOf(loan, year * MONTHS_PER_YEAR);

            plan.push({
                year: year,
                rate: (year <= loan.fixedYears ? loan.rate : loan.laterRate) / PERCENT,
                debt: debt,
                interest: loan.payment * MONTHS_PER_YEAR - (debt - remaining),
                repayment: debt - remaining,
                remaining: remaining,
            });
        }
        return plan;
    }

    /**
     * @param {{income: number, living: number, running: number, equity: number, transferTax: number,
     *        notary: number, agent: number, debtFree: number, rate: number, years: number,
     *        laterRate: number}} entries - as the fields of the page name them
     * @returns {{figures: object, sums: object, tables: {years: Array<object>}, charts: object,
     *        notices: Array<string>}|null} the key figures, the sums of all years of the loan, each of
     *        these years, the figures of each chart and the names of the notices that apply. null if
     *        the rules allow no price above zero
     */
    function budgetOf(entries) {
        if (!(entries.years >= 1) || !(entries.debtFree >= 1)) {
            return null;
        }

        const limits = limitsOf(entries);
        const payment = limits.payment;
        const loan = limits.loan;
        const price = limits.price;
        if (!(price > 0)) {
            return null;
        }
        const costs = entries.transferTax + entries.notary + entries.agent;

        const years = yearsOf({
            payment: payment,
            years: entries.debtFree,
            fixedYears: entries.years,
            rate: entries.rate,
            laterRate: entries.laterRate,
        });
        const fixed = years.slice(0, entries.years);
        const remainingDebt = fixed.length > 0 ? fixed[fixed.length - 1].remaining : 0;
        const interest = sumOf(years, 'interest');

        const purchaseCosts = price * costs / PERCENT;
        const firstInterest = loan * entries.rate / PERCENT / MONTHS_PER_YEAR;
        const notSpent = limits.left - payment;

        function column(rows, name) {
            return rows.map(function (row) {
                return row[name];
            });
        }

        // the part of the payment of a month, on average over each year
        function perMonth(name) {
            return column(years, name).map(function (amount) {
                return amount / MONTHS_PER_YEAR;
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
                left: limits.left,
                budgetPrice: limits.prices.budget,
                incomePrice: limits.prices.income,
                equityPrice: limits.prices.equity,
                payment: payment,
                notSpent: notSpent > NOTHING ? notSpent : 0,
                debtFree: entries.debtFree,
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
                // what the first payment pays back, as a fraction of the loan and for a whole year
                repaymentRate: loan > 0 ? (payment - firstInterest) * MONTHS_PER_YEAR / loan : null,
                remainingDebt: remainingDebt,
                remainingShare: loan > 0 ? remainingDebt / loan : null,
                interestWhileFixed: sumOf(fixed, 'interest'),
                interestOfAllYears: interest,
            },
            sums: {
                interest: interest,
                repayment: sumOf(years, 'repayment'),
            },
            tables: { years: years },
            // each with what stands along its axis, or null for what the page says there, and the figures of its
            // series in the order of the page
            charts: {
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
                payments: {
                    categories: column(years, 'year'),
                    series: [perMonth('repayment'), perMonth('interest')],
                },
                // from the day of the loan to the end of each year
                loan: {
                    categories: [0].concat(column(years, 'year')),
                    series: [[loan].concat(column(years, 'remaining')), [0].concat(interestUntil)],
                },
            },
            notices: [limits.left > 0 || limits.limit === 'equity' ? 'limit-' + limits.limit : 'nothing-left'],
        };
    }

    return {
        debtOf: debtOf,
        priceFor: priceFor,
        yearsOf: yearsOf,
        budgetOf: budgetOf,
    };
})();
