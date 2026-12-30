/*
 * What selling more and more shares of a security does, as a curve: the gain
 * of its oldest shares, as far as it counts for the tax, against the money
 * they are sold for. It goes from tranche to tranche in straight lines, and
 * it can bend both ways, because shares with a loss can stand behind shares
 * with a gain.
 *
 * The best sale is searched with simpler curves: the lowest line below a
 * curve that never bends down, and the highest one above it that never bends
 * up. For these it is right to take the piece with the smallest (or the
 * largest) gain first, whatever security it belongs to.
 *
 * Only figures in, figures out: nothing here knows the tax rate or the page.
 */
window.ppTaxSaleCurves = (function () {
    'use strict';

    const taxableOf = window.ppTaxSale.taxableOf;

    /** What the arithmetic may leave of an amount of money: far less than a cent. */
    const ROUNDING = 1e-7;

    /**
     * @param {{price: number, taxedPart: number, tranches: Array<{shares: number, buyPrice: number,
     *        deducted: number}>}} position - as for saleOf() in sale.js; the price and every number of
     *        shares are above zero
     * @returns {Array<{amount: number, gain: number, shares: number}>} the start, and a point after each tranche
     */
    function curveOf(position) {
        const curve = [{ amount: 0, gain: 0, shares: 0 }];

        position.tranches.forEach(function (tranche) {
            const last = curve[curve.length - 1];
            const shares = last.shares + tranche.shares;
            curve.push({
                amount: shares * position.price,
                gain: last.gain + tranche.shares * taxableOf(position, tranche),
                shares: shares,
            });
        });
        return curve;
    }

    /** The index of the last point that is not beyond the amount; never the end of the curve. */
    function pieceAt(curve, amount) {
        let low = 0;
        let high = curve.length - 2;
        while (low < high) {
            const middle = Math.ceil((low + high) / 2);
            if (curve[middle].amount <= amount) {
                low = middle;
            } else {
                high = middle - 1;
            }
        }
        return low;
    }

    /** A figure of a curve between its points: "gain" or "shares". */
    function at(curve, amount, field) {
        if (curve.length < 2) {
            return curve[0][field];
        }
        const index = pieceAt(curve, amount);
        const from = curve[index];
        const to = curve[index + 1];
        const part = Math.max(0, Math.min(1, (amount - from.amount) / (to.amount - from.amount)));

        return from[field] + (to[field] - from[field]) * part;
    }

    function slope(from, to) {
        return (to.gain - from.gain) / (to.amount - from.amount);
    }

    /**
     * The pieces of the simple line below (sign 1) or above (sign -1) a part of a curve.
     *
     * @returns {Array<{from: number, to: number, slope: number}>} from and to are points of the curve
     */
    function lineOf(curve, from, to, sign) {
        const line = [];
        for (let index = from; index <= to; index++) {
            while (line.length > 1) {
                const last = curve[line[line.length - 1]];
                const before = curve[line[line.length - 2]];
                if (sign * slope(before, last) < sign * slope(last, curve[index])) {
                    break;
                }
                line.pop();
            }
            line.push(index);
        }

        return line.slice(1).map(function (end, index) {
            return { from: line[index], to: end, slope: slope(curve[line[index]], curve[end]) };
        });
    }

    /** A part of a curve between two of its points, with its two simple lines. */
    function partOf(curve, from, to) {
        return { from: from, to: to, below: lineOf(curve, from, to, 1), above: lineOf(curve, from, to, -1) };
    }

    /**
     * The simple lines of several securities as one: the smallest or the
     * largest gain with which they can bring an amount together.
     *
     * @param {Array<Array<object>>} curves - of all securities
     * @param {Array<object>} parts - of each curve, as made by partOf()
     * @param {Array<number>} members - which of the curves belong to it
     * @param {string} side - "below" for the smallest gain, "above" for the largest
     */
    function poolOf(curves, parts, members, side) {
        const start = { amount: 0, gain: 0 };
        const pieces = [];

        members.forEach(function (index) {
            const first = curves[index][parts[index].from];
            start.amount += first.amount;
            start.gain += first.gain;
            parts[index][side].forEach(function (piece) {
                pieces.push({ curve: index, from: piece.from, to: piece.to, slope: piece.slope });
            });
        });
        const sign = side === 'below' ? 1 : -1;
        pieces.sort((one, other) => sign * (one.slope - other.slope));

        function widthOf(piece) {
            return curves[piece.curve][piece.to].amount - curves[piece.curve][piece.from].amount;
        }

        const points = [start];
        pieces.forEach(function (piece) {
            const last = points[points.length - 1];
            const width = widthOf(piece);
            points.push({ amount: last.amount + width, gain: last.gain + width * piece.slope });
        });

        return {
            least: start.amount,
            most: points[points.length - 1].amount,

            gain: function (amount) {
                return at(points, amount, 'gain');
            },

            /**
             * Writes what each security contributes to an amount.
             *
             * @param {Array<number>} amounts - of all securities; those of this pool are set
             * @returns {Array<{curve: number, point: number, gap: number}>} where a security ends within a
             *        piece of its line, if one does: the point of its curve next to it, and how far the
             *        curve is from the line there; 0 if the piece is one of the curve itself
             */
            split: function (amount, amounts) {
                members.forEach(function (index) {
                    amounts[index] = curves[index][parts[index].from].amount;
                });

                const open = [];
                pieces.every(function (piece, index) {
                    const missing = amount - points[index].amount;
                    const width = widthOf(piece);

                    if (missing > ROUNDING) {
                        amounts[piece.curve] = curves[piece.curve][piece.to].amount;
                    }
                    if (missing > ROUNDING && missing < width - ROUNDING) {
                        const curve = curves[piece.curve];
                        const end = curve[piece.from].amount + missing;
                        const onLine = curve[piece.from].gain + missing * piece.slope;

                        amounts[piece.curve] = end;
                        open.push({
                            curve: piece.curve,
                            point: Math.max(piece.from + 1, pieceAt(curve, end)),
                            gap: piece.to - piece.from > 1 ? Math.abs(at(curve, end, 'gain') - onLine) : 0,
                        });
                    }
                    return missing > width;
                });
                return open;
            },
        };
    }

    return { curveOf: curveOf, at: at, partOf: partOf, poolOf: poolOf };
})();
