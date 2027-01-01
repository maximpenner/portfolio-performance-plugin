/*
 * A property that is bought with a loan, rented out and sold at the end of
 * the fixed interest period. Every figure depends on what is entered in the
 * page, so all of the calculation runs in the page.
 *
 * Only figures in, figures out: nothing here knows the page. Nothing is
 * rounded either; that is done where a figure is written.
 *
 * What is entered arrives as it stands in the fields, a rate in percent. A
 * rate that is handed back is a fraction: 0.03 for 3 %.
 */
window.ppRentalProperty = (function () {
    'use strict';

    const PERCENT = 100;
    const MONTHS_PER_YEAR = 12;
    // in Germany the gain of a sale is taxed unless the property was held for at least this many years
    const YEARS_UNTIL_A_SALE_IS_TAX_FREE = 10;

    // the return is looked for between these two rates, by halving the range this many times
    const LOWEST_RETURN = -0.99;
    const HIGHEST_RETURN = 10;
    const HALVINGS = 100;

    function sumOf(rows, name) {
        return rows.reduce(function (sum, row) {
            return sum + row[name];
        }, 0);
    }

    /**
     * An annuity loan: the same payment each time, of which the interest takes less and less.
     *
     * @param {number} amount - what is borrowed
     * @param {number} rate - the interest per year, as a fraction
     * @param {number} repayment - what is paid back in the first year, as a fraction of the amount
     * @param {number} periods - payments per year; the interest is calculated as often
     * @param {number} years
     * @returns {{payment: number, years: Array<{debt: number, interest: number, repayment: number}>, debt: number}}
     *        the payment of a period, for each year the debt at its start and what is paid in it, and
     *        the debt that is left at the end
     */
    function loanOf(amount, rate, repayment, periods, years) {
        const payment = amount * (rate + repayment) / periods;
        const plan = [];
        let debt = amount;

        for (let year = 0; year < years; year++) {
            const paid = { debt: debt, interest: 0, repayment: 0 };

            for (let period = 0; period < periods; period++) {
                const interest = debt * rate / periods;
                // the last payment is what is left, and after it nothing is paid
                const repaid = Math.min(payment - interest, debt);

                paid.interest += interest;
                paid.repayment += repaid;
                debt -= repaid;
            }
            plan.push(paid);
        }

        return { payment: payment, years: plan, debt: debt };
    }

    /**
     * The internal rate of return: the rate per year at which all payments together are worth nothing today.
     *
     * @param {Array<number>} flows - the first one today, each further one a year later; above zero is
     *        money received, below zero money paid
     * @returns {number|null} null if there is no such rate between -99 % and 1000 %
     */
    function returnOf(flows) {
        function worthAt(rate) {
            return flows.reduce(function (sum, flow, year) {
                return sum + flow / Math.pow(1 + rate, year);
            }, 0);
        }

        let low = LOWEST_RETURN;
        let high = HIGHEST_RETURN;
        let atLow = worthAt(low);

        // without a change of sign between the two ends there is no rate to find
        if (!(atLow * worthAt(high) < 0)) {
            return null;
        }

        for (let step = 0; step < HALVINGS; step++) {
            const middle = (low + high) / 2;
            const atMiddle = worthAt(middle);

            if (atLow * atMiddle <= 0) {
                high = middle;
            } else {
                low = middle;
                atLow = atMiddle;
            }
        }
        return (low + high) / 2;
    }

    /**
     * @param {{year: number, land: number, building: number, transferTax: number, notary: number, agent: number,
     *        equity: number, area: number, rent: number, upkeep: number, depreciation: number, taxRate: number,
     *        loss: string, rate: number, repayment: number, years: number, payments: string, rentChange: number,
     *        upkeepChange: number, valueChange: number}} entries - as the fields of the page name them; loss is
     *        "counted" if a loss from renting lowers other taxes, payments is "yearly" for one payment a year
     * @returns {{figures: object, sums: object, tables: {years: Array<object>}, charts: object,
     *        notices: Array<string>}|null} the key figures, the sums of all years, each year, the figures of each
     *        chart and the names of the notices that apply. null if there is nothing to buy or no year to hold it
     */
    function planOf(entries) {
        const price = entries.land + entries.building;
        if (!(price > 0) || !(entries.years >= 1)) {
            return null;
        }

        const costs = price * (entries.transferTax + entries.notary + entries.agent) / PERCENT;
        const total = price + costs;
        // equity beyond the total cost is not needed
        const equity = Math.min(entries.equity, total);
        const borrowed = total - equity;
        const periods = entries.payments === 'yearly' ? 1 : MONTHS_PER_YEAR;
        const loan = loanOf(borrowed, entries.rate / PERCENT, entries.repayment / PERCENT, periods, entries.years);

        // the building is written off with its share of the purchase costs, the land is not
        const depreciable = entries.building + costs * entries.building / price;
        const taxRate = entries.taxRate / PERCENT;
        const firstRent = entries.area * entries.rent * MONTHS_PER_YEAR;
        const firstUpkeep = price * entries.upkeep / PERCENT;

        let writtenOff = 0;
        const years = loan.years.map(function (paid, index) {
            const rent = firstRent * Math.pow(1 + entries.rentChange / PERCENT, index);
            const upkeep = firstUpkeep * Math.pow(1 + entries.upkeepChange / PERCENT, index);
            // until nothing is left to write off
            const depreciation = Math.min(depreciable * entries.depreciation / PERCENT, depreciable - writtenOff);
            const taxable = rent - upkeep - depreciation - paid.interest;
            // a loss is a tax below zero: it lowers the tax on other income, if that counts
            const tax = (taxable < 0 && entries.loss !== 'counted' ? 0 : taxable) * taxRate;
            const payment = paid.interest + paid.repayment;

            writtenOff += depreciation;

            return {
                year: entries.year + index,
                // at the start of the year
                value: price * Math.pow(1 + entries.valueChange / PERCENT, index),
                debt: paid.debt,
                rent: rent,
                upkeep: upkeep,
                interest: paid.interest,
                repayment: paid.repayment,
                payment: payment,
                depreciation: depreciation,
                taxable: taxable,
                tax: tax,
                cashFlow: rent - upkeep - payment - tax,
            };
        });

        // the sale, at the end of the last year
        const salePrice = price * Math.pow(1 + entries.valueChange / PERCENT, entries.years);
        // taxed is what the sale brings above the cost of the property, less what was written off
        const isTaxed = entries.years < YEARS_UNTIL_A_SALE_IS_TAX_FREE;
        const saleTax = isTaxed ? Math.max(salePrice - (total - writtenOff), 0) * taxRate : 0;
        const payout = salePrice - loan.debt - saleTax;

        const cashFlows = sumOf(years, 'cashFlow');
        const gain = payout + cashFlows - equity;

        // the equity today, the cash flow at the end of each year, and the payout with the last one
        const flows = [-equity].concat(
            years.map(function (row, index) {
                return row.cashFlow + (index === years.length - 1 ? payout : 0);
            })
        );

        function column(name) {
            return years.map(function (row) {
                return row[name];
            });
        }

        const labels = years.map(function (row) {
            return String(row.year);
        });

        const notices = [];
        if (entries.equity > total) {
            notices.push('equity-above-cost');
        }
        if (saleTax > 0) {
            notices.push('sale-taxed');
        }

        return {
            figures: {
                price: price,
                purchaseCosts: costs,
                totalCost: total,
                equity: equity,
                equityShare: equity / price,
                loan: borrowed,
                loanShare: borrowed / price,
                paymentPerMonth: loan.payment * periods / MONTHS_PER_YEAR,
                paymentPerYear: loan.payment * periods,
                rent: firstRent,
                upkeep: firstUpkeep,
                depreciation: years[0].depreciation,
                grossYield: firstRent / price,
                netYield: (firstRent - firstUpkeep) / total,
                priceToRent: firstRent > 0 ? price / firstRent : null,
                cashFlowPerMonth: years[0].cashFlow / MONTHS_PER_YEAR,
                salePrice: salePrice,
                valueRise: salePrice / price - 1,
                remainingDebt: loan.debt,
                remainingShare: loan.debt / price,
                saleTax: saleTax,
                payout: payout,
                cashFlows: cashFlows,
                gain: gain,
                gainPerYear: gain / entries.years,
                gainPerMonth: gain / entries.years / MONTHS_PER_YEAR,
                returnOnEquity: returnOf(flows),
            },
            sums: {
                rent: sumOf(years, 'rent'),
                upkeep: sumOf(years, 'upkeep'),
                interest: sumOf(years, 'interest'),
                repayment: sumOf(years, 'repayment'),
                payment: sumOf(years, 'payment'),
                depreciation: writtenOff,
                taxable: sumOf(years, 'taxable'),
                tax: sumOf(years, 'tax'),
                cashFlow: cashFlows,
            },
            tables: { years: years },
            // each with what stands along its axis and the figures of its series, in the order of the page
            charts: {
                // one point more than years: the sale
                value: {
                    categories: labels.concat(String(entries.year + entries.years)),
                    series: [column('value').concat(salePrice), column('debt').concat(loan.debt)],
                },
                loan: { categories: labels, series: [column('interest'), column('repayment')] },
                flows: {
                    categories: labels,
                    series: [column('rent'), column('payment'), column('upkeep'), column('tax')],
                },
                cashFlow: { categories: labels, series: [column('cashFlow')] },
            },
            notices: notices,
        };
    }

    return {
        loanOf: loanOf,
        returnOf: returnOf,
        planOf: planOf,
    };
})();
