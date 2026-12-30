/*
 * Which shares to sell for an amount of cash: the sale after which the least
 * tax is due for the year, and among those the one that leaves the smallest
 * loss unused. A loss can also lower the tax on what was taxed before in the
 * year. This counts for the choice, but what comes back is no cash.
 *
 * A security gives its shares away first in, first out, so what can be
 * chosen is only how many shares of each security are sold, never which of
 * its tranches. What a sale brings and what is taxed says sale.js: a loss on
 * shares of a company lowers only gains on such shares, any other loss
 * lowers every gain. The two kinds are called "company" and "other", as in
 * loss_pots.js.
 *
 * What the bank taxed in the year before the sale, and the losses in its
 * loss pots, count like a sale that was made already: its gains are part of
 * all gains here, and what was taxed of them is known. What is left of the
 * exemption order is used like a loss: it is gone when the year is over.
 *
 * It is found in two searches: the first one for the smallest gain that has
 * to be taxed, the second one, among the sales with this taxed gain, for the
 * largest gain as a whole. What is missing to the taxed gain is the loss
 * that lowers no tax.
 *
 * Only figures in, figures out: nothing here knows the page. No amount is
 * rounded either; that is done where a figure is written.
 */
window.ppTaxBestSale = (function () {
    'use strict';

    const curveTools = window.ppTaxSaleCurves;
    const solving = window.ppTaxSolving;
    const net = window.ppTaxLossPots.net;

    /** What the arithmetic may leave of an amount of money: far less than a cent. */
    const ROUNDING = 1e-6;

    /** A sale that ends so close to the end of a tranche, in money, is meant to end there. */
    const NEARLY = 1e-4;

    function sum(figures) {
        return figures.reduce(function (total, figure) {
            return total + figure;
        }, 0);
    }

    /**
     * The best sale.
     *
     * @param {Array<{price: number, isCompanyShare: boolean, taxedPart: number, tranches: Array<{shares: number,
     *        buyPrice: number, deducted: number}>}>} positions - the securities of one securities account, all
     *        in one currency, as for saleOf() in sale.js; every price and every number of shares is above zero
     * @param {number} cash - above zero, what is to be left after tax
     * @param {number} taxRate - 0.26375 for 26.375 %, below 1
     * @param {{carried: object, gains: object, order: number}} year - the bank so far in the year of the sale, as for
     *        saleOf()
     * @returns {Array<number>|null} the shares to sell of each security, with decimals; whole_shares.js
     *        rounds them. null if all shares together do not bring the cash
     */
    function bestShares(positions, cash, taxRate, year) {
        // A sale is held as what is sold of each security, as an amount of money: "amounts"
        const curves = positions.map(curveTools.curveOf);
        const ends = curves.map((curve) => curve[curve.length - 1].amount);
        const members = { company: [], other: [] };
        positions.forEach(function (position, index) {
            members[position.isCompanyShare ? 'company' : 'other'].push(index);
        });

        // of the year before the sale: below zero if losses, or a part of the exemption order, are left for its gains
        const before = {
            company: year.gains.company - year.carried.company,
            other: year.gains.other - year.carried.other - year.order,
        };
        const taxedBefore = Math.max(0, net(before.company, before.other));

        /** The tax on a sale after which this gain is taxed in the whole year. */
        function taxAt(taxed) {
            return Math.max(0, taxed - taxedBefore) * taxRate;
        }

        /** Of the whole year. */
        function gainOf(amounts, kind) {
            const ofSale = members[kind].map((index) => curveTools.at(curves[index], amounts[index], 'gain'));
            return before[kind] + sum(ofSale);
        }

        /** Below zero if losses are left. */
        function taxable(amounts) {
            return net(gainOf(amounts, 'company'), gainOf(amounts, 'other'));
        }

        function paidOut(amounts) {
            return sum(amounts) - taxAt(taxable(amounts));
        }

        if (paidOut(ends) < cash - ROUNDING) {
            return null;
        }

        /** Sells more until the cash is reached: of the first securities named, then of the others. */
        function raised(amounts, first) {
            const result = amounts.slice();
            const order = first.concat(curves.map((_, index) => index));

            for (let place = 0; place < order.length && paidOut(result) < cash - ROUNDING; place++) {
                const index = order[place];
                const more = result.slice();
                more[index] = ends[index];
                // each share more pays out more, because no tax takes all of its gain
                if (paidOut(more) >= cash) {
                    more[index] = solving.firstEnough(function (amount) {
                        more[index] = amount;
                        return paidOut(more) >= cash;
                    }, result[index], ends[index]);
                }
                result[index] = more[index];
            }
            return result;
        }

        /** 5.99999992 shares of a tranche of 6 come from the arithmetic: all 6 are sold. */
        function tidied(amounts) {
            const open = [];
            const result = amounts.map(function (amount, index) {
                const end = curves[index].find((point) => Math.abs(point.amount - amount) < NEARLY);
                if (end === undefined) {
                    open.push(index);
                }
                return end === undefined ? amount : end.amount;
            });
            return open.length > 0 ? raised(result, open) : result;
        }

        /** The two pools of a side, and the amounts of the pool "other" that leave the rest to "company". */
        function poolsOf(parts, side) {
            const other = curveTools.poolOf(curves, parts, members.other, side);
            const company = curveTools.poolOf(curves, parts, members.company, side);

            return {
                // of the whole year, by what is sold of this kind
                otherGain: (amount) => before.other + other.gain(amount),
                companyGain: (amount) => before.company + company.gain(amount),
                least: other.least + company.least,
                most: other.most + company.most,
                lowest: (total) => Math.max(other.least, total - company.most),
                highest: (total) => Math.min(other.most, total - company.least),
                split: function (total, amount) {
                    const amounts = [];
                    const open = other.split(amount, amounts).concat(company.split(total - amount, amounts));
                    return { amounts: amounts, open: open };
                },
            };
        }

        /** Cuts the curve that is farthest from its simple line at one of the open ends. */
        function cutAt(parts, open) {
            return function () {
                const widest = open.reduce((one, other) => (one !== null && one.gap >= other.gap ? one : other), null);
                // however small it is: next to nothing, the line can be far flatter than the curve
                if (widest === null || widest.gap === 0) {
                    return [];
                }
                const index = widest.curve;
                return [[parts[index].from, widest.point], [widest.point, parts[index].to]].map(function (range) {
                    const smaller = parts.slice();
                    smaller[index] = curveTools.partOf(curves[index], range[0], range[1]);
                    return smaller;
                });
            };
        }

        /** For the first search: the smallest gain that has to be taxed. */
        function leastTaxed(parts) {
            const pools = poolsOf(parts, 'below');

            function bestSplit(total) {
                function taxedAt(amount) {
                    return net(pools.companyGain(total - amount), pools.otherGain(amount));
                }
                const amount = solving.lowest(taxedAt, pools.lowest(total), pools.highest(total));
                return { amount: amount, taxed: Math.max(0, taxedAt(amount)) };
            }

            function isEnough(total) {
                return total - taxAt(bestSplit(total).taxed) >= cash;
            }

            const fewest = pools.least - taxAt(bestSplit(pools.least).taxed);
            if (!isEnough(pools.most + ROUNDING) || fewest > cash + ROUNDING) {
                return null;
            }
            const from = Math.max(cash, pools.least);
            const total = Math.min(pools.most, isEnough(from) ? from : solving.firstEnough(isEnough, from, pools.most));
            const atTotal = bestSplit(total);
            const found = pools.split(total, atTotal.amount);
            const amounts = raised(found.amounts, found.open.map((end) => end.curve));

            return {
                atLeast: atTotal.taxed,
                cost: Math.max(0, taxable(amounts)),
                result: amounts,
                parts: cutAt(parts, found.open),
            };
        }

        /**
         * For the second search: the smallest loss that lowers no tax.
         *
         * @param {number} taxed - the gain that has to be taxed
         */
        function leastLoss(parts, taxed) {
            const total = cash + taxAt(taxed);
            const below = poolsOf(parts, 'below');
            const above = poolsOf(parts, 'above');
            let low = below.lowest(total);
            let high = below.highest(total);

            if (low > high + ROUNDING) {
                return null;
            }

            function taxedAt(amount) {
                return net(below.companyGain(total - amount), below.otherGain(amount));
            }
            function isAllowed(amount) {
                // stricter than between(), which must not refuse what is just allowed here
                return taxedAt(amount) <= taxed + ROUNDING / 2;
            }
            const middle = solving.lowest(taxedAt, low, high);
            if (!isAllowed(middle)) {
                return null;
            }
            // what is allowed lies around the middle, without gaps
            low = isAllowed(low) ? low : solving.firstEnough(isAllowed, low, middle);
            high = isAllowed(high) ? high : -solving.firstEnough((amount) => isAllowed(-amount), -high, -middle);

            function lossAt(amount) {
                const other = Math.min(taxed, above.otherGain(amount));
                return Math.max(0, taxed - other - above.companyGain(total - amount));
            }

            const amount = solving.lowest(lossAt, low, high);
            const least = below.split(total, amount);
            const most = above.split(total, amount);
            const amounts = between(least.amounts, most.amounts, taxed);

            return {
                atLeast: lossAt(amount),
                cost: amounts === null ? Infinity : taxed - gainOf(amounts, 'company') - gainOf(amounts, 'other'),
                result: amounts,
                parts: cutAt(parts, least.open.concat(most.open)),
            };
        }

        /**
         * Between two sales that bring the same with each kind of security: the one with
         * the largest gain that has no more than this to be taxed. null if there is none.
         */
        function between(least, most, taxed) {
            if (taxable(least) > taxed + ROUNDING) {
                return null;
            }
            // first the kind whose gains a loss of a company does not lower, then that of the companies
            const result = moved(least, most, 'other', taxed - Math.max(0, gainOf(least, 'company')));
            return moved(result, most, 'company', taxed - gainOf(result, 'other'));
        }

        /**
         * Moves money from what the first sale sells more of to what the second sells more
         * of, one pair of securities of a kind after the other, up to a gain of this kind.
         */
        function moved(from, to, kind, gain) {
            if (gainOf(to, kind) <= gainOf(from, kind)) {
                return from;
            }
            let amounts = from.slice();
            const surplus = from.map((amount, index) => amount - to[index]);
            // small ones are given up first and large ones taken first: fewer securities are sold
            const givers = members[kind].filter((index) => surplus[index] > 0).sort((a, b) => surplus[a] - surplus[b]);
            const takers = members[kind].filter((index) => surplus[index] < 0).sort((a, b) => surplus[a] - surplus[b]);

            function step(amount) {
                const result = amounts.slice();
                result[givers[0]] -= amount;
                result[takers[0]] += amount;
                return result;
            }

            while (givers.length > 0 && takers.length > 0) {
                const given = amounts[givers[0]] - to[givers[0]];
                const taken = to[takers[0]] - amounts[takers[0]];
                const most = Math.min(given, taken);

                if (gainOf(step(most), kind) > gain) {
                    return step(-solving.firstEnough((amount) => gainOf(step(-amount), kind) <= gain, -most, 0));
                }
                amounts = step(most);
                (given <= taken ? givers : takers).shift();
            }
            return amounts;
        }

        const everything = curves.map((curve) => curveTools.partOf(curve, 0, curve.length - 1));
        const first = solving.best(everything, leastTaxed, { cost: Infinity, result: null });

        const loss = first.cost - gainOf(first.result, 'company') - gainOf(first.result, 'other');
        const second = solving.best(
            everything,
            (parts) => leastLoss(parts, first.cost),
            { cost: loss, result: first.result }
        );

        return tidied(second.result).map((amount, index) => curveTools.at(curves[index], amount, 'shares'));
    }

    return { bestShares: bestShares };
})();
