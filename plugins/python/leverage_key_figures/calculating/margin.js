/*
 * The key figures of an account with shares and funds bought on credit. Every
 * figure depends on what is entered in the page, so all of the calculation
 * runs in the page.
 *
 * Only figures in, figures out: nothing here knows the page. Nothing is
 * rounded either; that is done where a figure is written.
 *
 * A rate and a fall of prices are fractions: 0.25 for 25 %.
 */
window.ppLeverageMargin = (function () {
    'use strict';

    // the page warns when less than this part of the account is left before positions are sold
    const CUSHION_WARNED_BELOW = 0.1;

    // of a curve: one point every percent, counted in percent to stay exact
    const CURVE_STEP = 1;
    const CURVE_END = 100;
    // the curve ends at the next ten percent that leave this much room behind what it must show
    const CURVE_ROOM = 10;
    const CURVE_ROUNDING = 10;
    // a curve that has nothing to show beyond is still this long
    const CURVE_SHORTEST = 30;
    // the leverage grows without end as the equity is used up; beyond this
    // many times the leverage at which positions are sold it is not drawn
    const LEVERAGE_SHOWN_UP_TO = 2;

    // less than this part of the securities is nothing: 0.07 has no exact binary
    // fraction, and a calculation with it can miss zero by as much as that
    const NOTHING = 1e-12;

    /**
     * What is left of the equity after the margin at a rate. All that is said about
     * an account comes from here, so that the state and the charts say the same.
     *
     * @param {object} account - as for figuresOf()
     * @returns {number} below zero if the equity does not cover the margin
     */
    function leftAt(account, rate) {
        // with shares and funds only, and without options, the equity is what the account is worth
        const left = account.securities - account.loan - account.securities * rate;
        return Math.abs(left) < account.securities * NOTHING ? 0 : left;
    }

    /**
     * @param {{securities: number, loan: number, initialRate: number, maintenanceRate: number}} account
     *        securities: what all positions are worth; loan: cash that is owed
     * @returns {{securities: number, loan: number, netLiquidation: number, equityWithLoan: number,
     *        initialMargin: number, maintenanceMargin: number, availableFunds: number,
     *        excessLiquidity: number, cushion: number|null, leverage: number|null,
     *        buyingPower: number, fallUntilSold: number|null}} cushion and leverage are null
     *        if the account is worth nothing; buyingPower is what can still be bought;
     *        fallUntilSold is null if there is no loan
     */
    function figuresOf(account) {
        const netLiquidation = account.securities - account.loan;
        // with shares and funds only, and without options, both are the same
        const equityWithLoan = netLiquidation;

        const initialMargin = account.securities * account.initialRate;
        const maintenanceMargin = account.securities * account.maintenanceRate;
        const availableFunds = leftAt(account, account.initialRate);
        const excessLiquidity = leftAt(account, account.maintenanceRate);

        return {
            securities: account.securities,
            loan: account.loan,
            netLiquidation: netLiquidation,
            equityWithLoan: equityWithLoan,
            initialMargin: initialMargin,
            maintenanceMargin: maintenanceMargin,
            availableFunds: availableFunds,
            excessLiquidity: excessLiquidity,
            cushion: netLiquidation > 0 ? excessLiquidity / netLiquidation : null,
            leverage: netLiquidation > 0 ? account.securities / netLiquidation : null,
            buyingPower: availableFunds > 0 ? availableFunds / account.initialRate : 0,
            fallUntilSold: fallUntil(account, account.maintenanceRate),
        };
    }

    /**
     * @param {object} figures - of figuresOf()
     * @returns {string} "sold": the equity no longer covers the margin to keep the
     *          positions, some are sold; "warned": little is left until then;
     *          "blocked": the equity is no more than the margin to open the
     *          positions, nothing is left for a new one; "fine" otherwise. The first that applies.
     */
    function stateOf(figures) {
        if (figures.excessLiquidity <= 0) {
            return 'sold';
        }
        if (figures.cushion !== null && figures.cushion < CUSHION_WARNED_BELOW) {
            return 'warned';
        }
        return figures.availableFunds <= 0 ? 'blocked' : 'fine';
    }

    /** The account after the prices of all securities fell by a fraction. The loan stays. */
    function after(account, fall) {
        return Object.assign({}, account, { securities: account.securities * (1 - fall) });
    }

    /**
     * How far the prices of all securities may fall until the equity is no
     * more than the margin at a rate.
     *
     * @param {object} account - as for figuresOf()
     * @param {number} rate - of the margin
     * @returns {number|null} zero or below if that is the case already; null
     *          if it never is, because nothing is owed
     */
    function fallUntil(account, rate) {
        if (!(account.loan > 0)) {
            return null;
        }
        // all of the value is margin: any loan is too much
        if (!(rate < 1)) {
            return 0;
        }
        // the same as 1 - loan / (securities * (1 - rate))
        return leftAt(account, rate) / (account.securities * (1 - rate));
    }

    /**
     * The two points a fall of prices leads to: from the first one on no new
     * position can be opened, at the second one positions are sold.
     *
     * @param {object} account - as for figuresOf()
     * @returns {Array<{name: string, fall: number, isReached: boolean, at: number}>} name:
     *          "blocked" or "sold"; fall: 0 if the point is reached already; at: the place
     *          of the fall in curveOf(), 1.5 is halfway between its second and third point.
     *          Empty if nothing is owed: a fall of prices leads to neither then
     */
    function limitsOf(account) {
        return [['blocked', account.initialRate], ['sold', account.maintenanceRate]]
            .map(function (limit) {
                return { name: limit[0], until: fallUntil(account, limit[1]) };
            })
            .filter(function (limit) {
                return limit.until !== null;
            })
            .map(function (limit) {
                const fall = Math.max(limit.until, 0);
                return { name: limit.name, fall: fall, isReached: limit.until <= 0, at: fall * 100 / CURVE_STEP };
            });
    }

    /** The leverage at which positions are sold: the equity is exactly the margin to keep them. */
    function leverageLimitOf(account) {
        return 1 / account.maintenanceRate;
    }

    /**
     * The figures for a row of falls of prices: from none to a little beyond
     * the points of limitsOf(), and beyond a fall that must be contained.
     *
     * @param {object} account - as for figuresOf()
     * @param {number} contained - a fall the curve shows in any case
     * @returns {Array<{fall: number, excessLiquidity: number, availableFunds: number,
     *          leverage: number|null}>} leverage is null where it is not drawn
     */
    function curveOf(account, contained) {
        const limits = limitsOf(account);
        const limit = leverageLimitOf(account);

        function endFor(fall) {
            return Math.ceil((fall * 100 + CURVE_ROOM) / CURVE_ROUNDING) * CURVE_ROUNDING;
        }

        const falls = limits.map(function (point) {
            return point.fall;
        });
        const end = limits.length === 0
            ? CURVE_END
            : Math.min(CURVE_END, Math.max(CURVE_SHORTEST, endFor(Math.max.apply(null, falls.concat(contained)))));

        const points = [];
        for (let percent = 0; percent <= end; percent += CURVE_STEP) {
            const figures = figuresOf(after(account, percent / 100));
            const isDrawn = figures.leverage !== null && figures.leverage <= limit * LEVERAGE_SHOWN_UP_TO;

            points.push({
                fall: percent / 100,
                excessLiquidity: figures.excessLiquidity,
                availableFunds: figures.availableFunds,
                leverage: isDrawn ? figures.leverage : null,
            });
        }
        return points;
    }

    return {
        figuresOf: figuresOf,
        stateOf: stateOf,
        after: after,
        fallUntil: fallUntil,
        limitsOf: limitsOf,
        leverageLimitOf: leverageLimitOf,
        curveOf: curveOf,
    };
})();
