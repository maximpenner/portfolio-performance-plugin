/*
 * What the tabs show about the bookings that are chosen. Nothing of a page is
 * used here, so it can run outside of one.
 *
 * A booking is { at: "2024-01-31T00:00", amount: -500, ... }. Below zero it
 * went out. Days are those of the texts: no time zone plays a part.
 */
window.transactionStatistics = (function () {
    'use strict';

    const DAY = 24 * 60 * 60 * 1000;
    const MONTHS = 12;
    /** how many bars a histogram of equally wide ones has at least */
    const FEWEST_BARS = 6;
    /** the largest figure is so many times the one in the middle: the bars get wider and wider */
    const FAR_APART = 10;
    /** how many months one period has */
    const LENGTHS = { month: 1, quarter: 3, year: 12 };

    function monthOf(at) {
        return Number(at.slice(0, 4)) * MONTHS + Number(at.slice(5, 7)) - 1;
    }

    function dateOf(at) {
        return new Date(at.slice(0, 10) + 'T00:00:00Z');
    }

    function sum(figures) {
        return figures.reduce(function (total, figure) {
            return total + figure;
        }, 0);
    }

    /**
     * The bookings of some groups, of one account or of all, in a period.
     *
     * @param {{groups: Array<string>, account: (number|null), from: string, to: string}} choice - an empty end
     *        is no limit
     */
    function chosen(bookings, choice) {
        return bookings.filter(function (booking) {
            return choice.groups.indexOf(booking.group) >= 0
                && (choice.account === null || booking.account === choice.account)
                && (!choice.from || booking.at >= choice.from)
                && (!choice.to || booking.at <= choice.to);
        });
    }

    /** The figures above the tabs; null without a booking. Sizes have no sign. */
    function summary(bookings) {
        if (!bookings.length) {
            return null;
        }
        const sizes = bookings.map(function (booking) {
            return Math.abs(booking.amount);
        }).sort(function (a, b) {
            return a - b;
        });

        return {
            count: sizes.length,
            total: sum(bookings.map(function (booking) { return booking.amount; })),
            average: sum(sizes) / sizes.length,
            median: median(sizes),
            largest: sizes[sizes.length - 1],
        };
    }

    /**
     * What came in and went out in each month, quarter or year, also in those without a booking.
     *
     * @param {string} from - a day in the first period
     * @param {string} to - a day in the last one
     * @param {number} most - so many periods at most: the last ones
     * @returns {{periods: Array<object>, isCut: boolean}} each with its year, its number in the year counted from
     *          0, "incoming", "outgoing" (below zero) and "total", which is everything up to its end
     */
    function perPeriod(bookings, length, from, to, most) {
        const months = LENGTHS[length];
        const first = Math.floor(monthOf(from) / months);
        const last = Math.floor(monthOf(to) / months);
        const start = Math.max(first, last - most + 1);

        const periods = [];
        for (let number = start; number <= last; number++) {
            periods.push({
                year: Math.floor(number * months / MONTHS),
                part: number % (MONTHS / months),
                incoming: 0,
                outgoing: 0,
                total: 0,
            });
        }

        let before = 0;
        bookings.forEach(function (booking) {
            const period = periods[Math.floor(monthOf(booking.at) / months) - start];
            if (period) {
                period[booking.amount < 0 ? 'outgoing' : 'incoming'] += booking.amount;
            } else {
                before += booking.amount;
            }
        });
        periods.forEach(function (period) {
            before += period.incoming + period.outgoing;
            period.total = before;
        });

        return { periods: periods, isCut: start > first };
    }

    /** The number of this place in 1, 2, 5, 10, 20, 50 and so on; place 0 is 1, and -1 is 0.5. */
    function roundNumber(place) {
        const power = Math.floor(place / 3);
        const step = [1, 2, 5][place - 3 * power];
        // 10 to the power of -2 is not exactly a hundredth
        return power < 0 ? step / Math.pow(10, -power) : step * Math.pow(10, power);
    }

    /** The place of the largest such number that is not above a figure. */
    function placeOf(figure) {
        let place = 3 * Math.floor(Math.log10(figure)) - 1;
        while (roundNumber(place + 1) <= figure * (1 + 1e-9)) {
            place++;
        }
        return place;
    }

    function median(sorted) {
        const half = Math.floor(sorted.length / 2);
        return sorted.length % 2 ? sorted[half] : (sorted[half - 1] + sorted[half]) / 2;
    }

    /**
     * A histogram of figures above zero. Its bars are equally wide and begin at zero. If some figures are far above
     * the others, the bars begin at 1, 2, 5, 10, 20, 50 and so on instead: otherwise nearly all figures would be in
     * the first one.
     *
     * @param {boolean} isWhole - the figures are whole numbers, and no bar is narrower than 1
     * @returns {Array<{from: number, to: number, count: number}>} "to" is not part of the bar
     */
    function histogram(figures, isWhole) {
        if (!figures.length) {
            return [];
        }
        const sorted = figures.slice().sort(function (a, b) {
            return a - b;
        });
        const largest = sorted[sorted.length - 1];
        const isGrowing = largest > FAR_APART * median(sorted);
        const width = Math.max(roundNumber(placeOf(largest / FEWEST_BARS)), isWhole ? 1 : 0);

        // nothing is below 1 in whole numbers
        const first = isGrowing ? placeOf(sorted[0]) : isWhole && width === 1 ? 1 : 0;
        const numberOf = isGrowing ? placeOf : function (figure) {
            // a figure at the limit of two bars is in the upper one
            return Math.floor(figure / width + 1e-9);
        };
        const limitOf = isGrowing ? roundNumber : function (number) {
            return number * width;
        };

        const bars = [];
        for (let number = first; number <= numberOf(largest); number++) {
            bars.push({ from: limitOf(number), to: limitOf(number + 1), count: 0 });
        }
        sorted.forEach(function (figure) {
            bars[numberOf(figure) - first].count++;
        });
        return bars;
    }

    function sizes(bookings) {
        return histogram(bookings.map(function (booking) {
            return Math.abs(booking.amount);
        }), false);
    }

    /**
     * How many bookings, or how much money without its sign, in each month of the year, on each day of the month and
     * on each day of the week, which begins with Monday.
     */
    function rhythm(bookings, isAmount) {
        const found = {
            months: Array(MONTHS).fill(0),
            days: Array(31).fill(0),
            weekdays: Array(7).fill(0),
        };
        bookings.forEach(function (booking) {
            const date = dateOf(booking.at);
            const weight = isAmount ? Math.abs(booking.amount) : 1;
            found.months[date.getUTCMonth()] += weight;
            found.days[date.getUTCDate() - 1] += weight;
            found.weekdays[(date.getUTCDay() + 6) % 7] += weight;
        });
        return found;
    }

    /** A histogram of the days from one booking to the next. Several on one day count as one. */
    function pauses(bookings) {
        const days = Array.from(new Set(bookings.map(function (booking) {
            return dateOf(booking.at).getTime() / DAY;
        }))).sort(function (a, b) {
            return a - b;
        });

        return histogram(days.slice(1).map(function (day, place) {
            return day - days[place];
        }), true);
    }

    /**
     * @returns {Array<{year: number, months: Array<number|null>, total: number}>} the years with a booking, the
     *          latest first; a month without one is null
     */
    function calendar(bookings) {
        const years = new Map();
        bookings.forEach(function (booking) {
            const year = Number(booking.at.slice(0, 4));
            if (!years.has(year)) {
                years.set(year, { year: year, months: Array(MONTHS).fill(null), total: 0 });
            }
            const row = years.get(year);
            const month = Number(booking.at.slice(5, 7)) - 1;
            row.months[month] = (row.months[month] || 0) + booking.amount;
            row.total += booking.amount;
        });

        return Array.from(years.values()).sort(function (a, b) {
            return b.year - a.year;
        });
    }

    /** The largest bookings, whatever their sign; of equal ones the latest first. */
    function largest(bookings, most) {
        return bookings.slice().sort(function (a, b) {
            return Math.abs(b.amount) - Math.abs(a.amount) || (a.at < b.at ? 1 : a.at > b.at ? -1 : 0);
        }).slice(0, most);
    }

    return {
        chosen: chosen,
        summary: summary,
        perPeriod: perPeriod,
        sizes: sizes,
        rhythm: rhythm,
        pauses: pauses,
        calendar: calendar,
        largest: largest,
    };
})();
