/*
 * Ways to solve an equation or to find the best of many possibilities by
 * trying. Only figures in, figures out: nothing here knows shares or taxes.
 */
window.ppTaxSolving = (function () {
    'use strict';

    /** A result that could be better by no more than this is taken: half a cent. */
    const PRECISION = 0.005;

    /** Halving a range this often leaves nothing of it. */
    const HALVINGS = 60;

    /** The search ends here with the best result found so far, so that the page never waits for long. */
    const MOST_STEPS = 2000;

    /** The part of a range that stays in each step of lowest(), so that one of the two figures is used again. */
    const GOLDEN = (Math.sqrt(5) - 1) / 2;

    /**
     * Where a figure goes from "not yet" to "enough", by halving.
     *
     * @param {function(number): boolean} isEnough - false up to a point, and true from there on
     * @param {number} low - not enough, or the smallest that is allowed
     * @param {number} high - enough
     */
    function firstEnough(isEnough, low, high) {
        for (let step = 0; step < HALVINGS && low < high; step++) {
            const middle = (low + high) / 2;
            if (isEnough(middle)) {
                high = middle;
            } else {
                low = middle;
            }
        }
        return high;
    }

    /** Where a function that bends only up is lowest in a range. */
    function lowest(valueOf, low, high) {
        if (!(high > low)) {
            return low;
        }
        let first = high - (high - low) * GOLDEN;
        let second = low + (high - low) * GOLDEN;
        let atFirst = valueOf(first);
        let atSecond = valueOf(second);

        for (let step = 0; step < HALVINGS; step++) {
            if (atFirst <= atSecond) {
                high = second;
                second = first;
                atSecond = atFirst;
                first = high - (high - low) * GOLDEN;
                atFirst = valueOf(first);
            } else {
                low = first;
                first = second;
                atFirst = atSecond;
                second = low + (high - low) * GOLDEN;
                atSecond = valueOf(second);
            }
        }
        return (low + high) / 2;
    }

    /**
     * The best of all possibilities. They are looked at in groups: of a
     * group is known what none of it can be better than. A group that could
     * be better than the best one found is taken apart, the most promising
     * first.
     *
     * @param {object} everything - the group of all possibilities
     * @param {function(object): ({atLeast: number, cost: number, result: *, parts: function(): Array}|null)} look -
     *        at a group: what each of it costs at least, one possibility with its cost (Infinity: none found),
     *        and the smaller groups it consists of. null if nothing in it is possible
     * @param {{cost: number, result: *}} known - a possibility to begin with
     * @returns {{cost: number, result: *}}
     */
    function best(everything, look, known) {
        let found = known;
        const open = [];

        function consider(group) {
            const seen = look(group);
            if (seen === null) {
                return;
            }
            if (seen.cost < found.cost) {
                found = { cost: seen.cost, result: seen.result };
            }
            if (seen.atLeast < found.cost - PRECISION) {
                open.push(seen);
            }
        }

        consider(everything);

        for (let step = 0; step < MOST_STEPS && open.length > 0; step++) {
            let next = 0;
            for (let index = 1; index < open.length; index++) {
                if (open[index].atLeast < open[next].atLeast) {
                    next = index;
                }
            }
            const group = open[next];
            open[next] = open[open.length - 1];
            open.pop();

            if (group.atLeast >= found.cost - PRECISION) {
                break;
            }
            group.parts().forEach(consider);
        }
        return found;
    }

    return { firstEnough: firstEnough, lowest: lowest, best: best };
})();
