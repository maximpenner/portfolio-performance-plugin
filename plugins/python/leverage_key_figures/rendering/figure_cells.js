/*
 * Connects the fields of the account with the calculation in margin.js:
 * reads what is entered, has the key figures calculated and writes them into
 * the cells and the charts. Nothing is calculated here.
 *
 * Writing and reading figures and keeping what is entered is done by
 * pp-fields.js of plugins/shared/web.
 */
(function () {
    'use strict';

    const source = document.getElementById('leverage-figure-data');
    if (!source) {
        return;
    }

    const data = JSON.parse(source.textContent);
    const calculation = window.ppLeverageMargin;

    const PERCENT_DECIMALS = 2;
    const LEVERAGE_DECIMALS = 2;
    // a rate and a fall are entered in percent and calculated with as fractions
    const PERCENT = 100;

    function all(selector, parent) {
        return Array.from((parent || document).querySelectorAll(selector));
    }

    // figures in the language of Portfolio Performance, and fields that keep what is entered
    const fields = window.ppFields({
        format: data.format,
        // { account: { securities: 100000, loan: 40000, initialRate: 50, ..., currency: "EUR", fall: 20 } }
        key: 'account',
        changed: function () {
            update();
        },
        kept: function (isKept) {
            notice('not-kept', !isKept);
        },
    });

    function percent(value) {
        return fields.percent(value, PERCENT_DECIMALS);
    }

    // how each figure of a row is written
    const FIGURES = {
        securities: fields.amount,
        loan: fields.amount,
        netLiquidation: fields.amount,
        equityWithLoan: fields.amount,
        initialMargin: fields.amount,
        maintenanceMargin: fields.amount,
        availableFunds: fields.amount,
        excessLiquidity: fields.amount,
        cushion: function (value) {
            return value === null ? data.texts.missing : percent(value);
        },
        leverage: function (value) {
            return value === null ? data.texts.missing : fields.format(value, LEVERAGE_DECIMALS);
        },
        buyingPower: fields.amount,
        fallUntilSold: function (value) {
            if (value === null) {
                return data.texts.never;
            }
            return value <= 0 ? data.texts.reached : percent(value);
        },
    };

    // a figure of these below zero is what the page warns of
    const IS_RED_BELOW_ZERO = ['netLiquidation', 'availableFunds', 'excessLiquidity', 'cushion'];

    // --------------------------------------------------------------- page

    // which figure may stand in which field
    const IS_VALID = {
        securities: function (value) {
            return value > 0;
        },
        loan: function (value) {
            return value >= 0;
        },
        initialRate: function (value) {
            return value > 0 && value <= PERCENT;
        },
        maintenanceRate: function (value) {
            return value > 0 && value <= PERCENT;
        },
        fall: function (value) {
            return value >= 0 && value < PERCENT;
        },
    };

    // what counts now for each field; null if what stands in it cannot be used
    const entries = {};

    all('input[data-margin-figure]').forEach(function (field) {
        const name = field.dataset.marginFigure;
        entries[name] = fields.figure(field, name, data.example[name].text, IS_VALID[name]);
    });

    all('input[data-margin-text]').forEach(function (field) {
        const name = field.dataset.marginText;
        entries[name] = fields.text(field, name, data.example[name]);
    });

    // the cells of each row, found once
    const cells = {};
    all('span[data-margin-row]').forEach(function (cell) {
        (cells[cell.dataset.marginRow] || (cells[cell.dataset.marginRow] = [])).push(cell);
    });

    /**
     * @param {object|null} figures - of figuresOf() in margin.js
     * @param {string} currency - of its amounts
     */
    function show(row, figures, currency) {
        (cells[row] || []).forEach(function (cell) {
            const field = cell.dataset.margin;
            const value = figures === null ? null : figures[field];

            cell.textContent = figures === null ? data.texts.missing : FIGURES[field](value, currency);
            cell.classList.toggle('pp-negative', IS_RED_BELOW_ZERO.indexOf(field) >= 0 && value !== null && value < 0);
        });
    }

    function notice(name, isShown) {
        all('[data-margin-notice="' + name + '"]').forEach(function (hint) {
            hint.hidden = !isShown;
        });
    }

    // the charts by name, each as what draws other figures in it
    const charts = {};
    all('[data-margin-chart]').forEach(function (place) {
        charts[place.dataset.marginChart] = fields.chart(place.querySelector('pp-chart'));
    });

    /**
     * @param {string} name - of the chart
     * @param {?Array<string>} categories - what stands along the axis; null to leave it as it is
     * @param {Array<Array<number>>} values - the figures of each series, in the order in which the chart names them
     * @param {string} [unit] - of the figures, if they are amounts
     * @param {Array<object>} [marks] - of marksOf()
     */
    function draw(name, categories, values, unit, marks) {
        if (charts[name]) {
            charts[name](categories, values, unit, marks);
        }
    }

    /**
     * The arrows of a chart.
     *
     * @param {Array<object>} limits - of limitsOf() in margin.js
     * @param {{blocked: number, sold: number}} series - the line each of them is on
     */
    function marksOf(limits, series) {
        return limits.map(function (limit) {
            const texts = data.marks[limit.name];
            return {
                series: series[limit.name],
                at: limit.at,
                text: limit.isReached ? texts.reached : texts.ahead.replace('{fall}', percent(limit.fall)),
            };
        });
    }

    // -------------------------------------------------------------- update

    function update() {
        const now = {};
        Object.keys(entries).forEach(function (name) {
            now[name] = entries[name]();
        });

        const isComplete = Object.keys(now).every(function (name) {
            return now[name] !== null;
        });

        const account = !isComplete ? null : {
            securities: now.securities,
            loan: now.loan,
            initialRate: now.initialRate / PERCENT,
            maintenanceRate: now.maintenanceRate / PERCENT,
        };
        const fall = isComplete ? now.fall / PERCENT : null;

        const figures = account === null ? null : calculation.figuresOf(account);
        const afterFall = account === null ? null : calculation.figuresOf(calculation.after(account, fall));

        show('now', figures, now.currency);
        show('after-fall', afterFall, now.currency);

        const state = figures === null ? null : calculation.stateOf(figures);
        notice('no-result', figures === null);
        ['sold', 'warned', 'blocked'].forEach(function (name) {
            notice(name, state === name);
        });

        draw(
            'parts',
            null,
            figures === null ? [] : [
                [figures.loan, figures.loan],
                [figures.maintenanceMargin, figures.initialMargin],
                [figures.excessLiquidity, figures.availableFunds],
            ],
            now.currency
        );

        const curve = account === null ? [] : calculation.curveOf(account, fall);
        const falls = curve.map(function (point) {
            return fields.format(point.fall * PERCENT, 0);
        });
        const limits = account === null ? [] : calculation.limitsOf(account);

        draw(
            'liquidity',
            falls,
            [
                curve.map(function (point) {
                    return point.excessLiquidity;
                }),
                curve.map(function (point) {
                    return point.availableFunds;
                }),
            ],
            now.currency,
            // each where its figure is used up
            marksOf(limits, { sold: 0, blocked: 1 })
        );

        const limit = account === null ? null : calculation.leverageLimitOf(account);
        draw(
            'leverage',
            falls,
            [
                curve.map(function (point) {
                    return point.leverage;
                }),
                curve.map(function () {
                    return limit;
                }),
            ],
            // a leverage has no unit
            '',
            // positions are sold where the leverage meets the level line; if they are
            // already, the leverage is beyond it
            marksOf(limits, { sold: state === 'sold' ? 0 : 1, blocked: 0 })
        );
    }

    update();
})();
