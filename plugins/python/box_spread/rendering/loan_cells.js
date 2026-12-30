/*
 * Connects the fields of the conditions with the calculation in loan.js:
 * reads what is entered, has the loan calculated and writes the results into
 * the cells and the chart. Nothing is calculated here.
 *
 * Writing and reading figures and keeping what is entered is done by
 * pp-fields.js of plugins/shared/web.
 */
(function () {
    'use strict';

    const source = document.getElementById('box-spread-loan-data');
    if (!source) {
        return;
    }

    const data = JSON.parse(source.textContent);
    const calculation = window.ppBoxSpreadLoan;

    const RATE_DECIMALS = 3;
    // of a rate along the axis of the curve, which has a point every 0.02 %
    const CURVE_DECIMALS = 2;

    function all(selector, parent) {
        return Array.from((parent || document).querySelectorAll(selector));
    }

    // figures in the language of Portfolio Performance, and fields that keep what is entered
    const fields = window.ppFields({
        format: data.format,
        // { conditions: { upperStrike: 5200, ..., currency: "EUR", start: "2027-01-15", expiry: "2027-06-18" } }
        key: 'conditions',
        changed: function () {
            update();
        },
        kept: function (isKept) {
            all('[data-loan="not-kept"]').forEach(function (hint) {
                hint.hidden = isKept;
            });
        },
    });

    // how each figure of a row is written
    const FIGURES = {
        days: function (value) {
            return fields.format(value, 0);
        },
        fillPrice: function (value) {
            return fields.plain(value);
        },
        proceeds: fields.amount,
        faceValue: fields.amount,
        interest: fields.amount,
        rate: function (value) {
            return fields.percent(value, RATE_DECIMALS);
        },
    };

    // --------------------------------------------------------------- page

    // which figure may stand in which field
    const IS_VALID = {
        upperStrike: function (value) {
            return value > 0;
        },
        lowerStrike: function (value) {
            return value >= 0;
        },
        multiplier: function (value) {
            return value > 0;
        },
        fees: function (value) {
            return value >= 0;
        },
        fillPrice: function (value) {
            return value > 0;
        },
        priceStep: function (value) {
            return value > 0;
        },
    };

    // what counts now for each condition; null if what stands in its field cannot be used
    const conditions = {};

    all('input[data-loan-figure]').forEach(function (field) {
        const name = field.dataset.loanFigure;
        conditions[name] = fields.figure(field, name, data.example[name].text, IS_VALID[name]);
    });

    all('input[data-loan-text]').forEach(function (field) {
        const name = field.dataset.loanText;
        conditions[name] = fields.text(field, name, data.example[name]);
    });

    all('input[data-loan-day]').forEach(function (field) {
        const name = field.dataset.loanDay;
        conditions[name] = fields.day(field, name, data.example[name]);
    });

    // the cells of each row, found once
    const cells = {};
    all('span[data-loan-row]').forEach(function (cell) {
        (cells[cell.dataset.loanRow] || (cells[cell.dataset.loanRow] = [])).push(cell);
    });

    /**
     * @param {object|null} loan - of loanOf() in loan.js
     * @param {string} currency - of its amounts
     */
    function show(row, loan, currency) {
        (cells[row] || []).forEach(function (cell) {
            const field = cell.dataset.loan;

            cell.textContent = loan === null ? data.missing : FIGURES[field](loan[field], currency);
        });
    }

    const drawCurve = fields.chart(document.querySelector('[data-loan="curve"] pp-chart'));

    // -------------------------------------------------------------- update

    function update() {
        const now = {};
        Object.keys(conditions).forEach(function (name) {
            now[name] = conditions[name]();
        });

        const isComplete = Object.keys(now).every(function (name) {
            return now[name] !== null;
        });

        const days = isComplete ? calculation.daysBetween(now.start, now.expiry) : null;
        const agreed = {
            upperStrike: now.upperStrike,
            lowerStrike: now.lowerStrike,
            multiplier: now.multiplier,
            fees: now.fees,
            days: days,
        };

        function loanAt(fillPrice) {
            return days === null ? null : calculation.loanOf(agreed, fillPrice);
        }

        const loan = loanAt(now.fillPrice);

        show('as-entered', loan, now.currency);
        show('step-down', loan === null ? null : loanAt(now.fillPrice - now.priceStep), now.currency);
        show('step-up', loan === null ? null : loanAt(now.fillPrice + now.priceStep), now.currency);

        all('[data-loan="no-result"]').forEach(function (hint) {
            hint.hidden = loan !== null;
        });

        const curve = loan === null ? [] : calculation.curveOf(agreed, loan.rate);
        drawCurve(
            curve.map(function (point) {
                return fields.percent(point.rate, CURVE_DECIMALS);
            }),
            [
                curve.map(function (point) {
                    return point.fillPrice;
                }),
                curve.map(function () {
                    return loan.fillPrice;
                }),
            ]
        );
    }

    update();
})();
