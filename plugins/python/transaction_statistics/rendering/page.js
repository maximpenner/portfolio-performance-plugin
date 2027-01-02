/*
 * Shows the bookings that are chosen above the tabs: writes the figures, hands
 * the charts what they draw, and fills the calendar and the table of the largest
 * ones. Everything is calculated by statistics.js.
 */
(function () {
    'use strict';

    const data = JSON.parse(document.getElementById('transaction-statistics-data').textContent);
    const texts = data.texts;
    const statistics = window.transactionStatistics;
    const filter = document.querySelector('pp-period');
    const view = document.getElementById('statistics-view');
    const account = document.getElementById('statistics-account');
    const length = document.getElementById('statistics-length');
    const measure = document.getElementById('statistics-measure');

    const first = data.bookings[0].at;
    const last = data.bookings[data.bookings.length - 1].at;

    // only to write figures: nothing that is entered here is kept
    const fields = window.ppFields({ format: data.format, key: 'transaction-statistics' });

    /** The element with this name in "data-statistics". */
    function part(name) {
        return document.querySelector('[data-statistics="' + name + '"]');
    }

    /** "{month} {year}" with what is handed over */
    function filled(text, contents) {
        return text.replace(/\{(\w+)\}/g, function (_, name) {
            return contents[name];
        });
    }

    function amount(value) {
        return fields.amount(value, data.currency);
    }

    /**
     * Draws other figures in a chart.
     *
     * @returns {function(Array<string>, Array<Array<number>>, object=)} gets the texts along the axis, the figures of
     *          each series, and what else is different. A series without any figure but zero is left out, if
     *          another one has some
     */
    function chartIn(name) {
        const chart = part(name).querySelector('pp-chart');
        const made = JSON.parse(chart.querySelector('[type="application/json"]').textContent);

        return function (categories, figures, others) {
            const series = made.series.map(function (entry, place) {
                return Object.assign({}, entry, { values: figures[place] });
            });
            const filledOnes = series.filter(function (entry) {
                return entry.values.some(Boolean);
            });
            chart.update(Object.assign({}, made, {
                categories: categories,
                series: filledOnes.length ? filledOnes : series.slice(0, 1),
            }, others));
        };
    }

    const draw = {};
    ['time', 'running', 'sizes', 'months', 'days', 'weekdays', 'pauses'].forEach(function (name) {
        draw[name] = chartIn(name);
    });
    const largest = fields.rows(part('bookings').querySelector('table'));
    const calendar = fields.rows(part('calendar').querySelector('table'));

    // ---------------------------------------------------------------- tabs

    function showOverTime(bookings, period) {
        // from the first booking of all to the last one, as far as the period goes: a year without a booking is seen
        const from = period.from > first ? period.from : first;
        const to = period.to && period.to < last ? period.to : last;
        const found = statistics.perPeriod(bookings, length.value, from, to, data.mostPeriods);

        const names = found.periods.map(function (time) {
            if (length.value === 'year') {
                return String(time.year);
            }
            return filled(texts[length.value], {
                year: time.year,
                number: time.part + 1,
                month: texts.months[time.part],
            });
        });
        function all(name) {
            return found.periods.map(function (time) {
                return time[name];
            });
        }

        draw.time(names, [all('incoming'), all('outgoing')]);
        draw.running(names, [all('total')]);
        part('cut').hidden = !found.isCut;
    }

    function countsOf(bars) {
        return [bars.map(function (bar) {
            return bar.count;
        })];
    }

    function showSizes(bookings) {
        const bars = statistics.sizes(bookings);

        draw.sizes(bars.map(function (bar) {
            // with decimals only where they are needed: 0.5
            return filled(texts.range, { from: fields.plain(bar.from, 0), to: fields.plain(bar.to, 0) });
        }), countsOf(bars));
    }

    function showRhythm(bookings) {
        const isAmount = measure.value === 'amount';
        const found = statistics.rhythm(bookings, isAmount);
        const others = { yLabel: texts.measures[measure.value] };
        if (isAmount) {
            Object.assign(others, { unit: data.currency, decimals: 2 });
        }

        function drawAs(name, categories) {
            draw[name](categories, [found[name]], Object.assign({}, others, {
                series: [{ label: others.yLabel, values: found[name] }],
            }));
        }
        drawAs('months', texts.months);
        drawAs('days', found.days.map(function (_, place) {
            return String(place + 1);
        }));
        drawAs('weekdays', texts.weekdays);

        const bars = statistics.pauses(bookings);
        part('pauses').hidden = !bars.length;
        if (bars.length) {
            draw.pauses(bars.map(function (bar) {
                // whole days: the first is 1, and the last one of a bar is the one before the next bar
                const start = Math.max(bar.from, 1);
                const end = bar.to - 1;
                return start === end ? String(end) : filled(texts.range, { from: start, to: end });
            }), countsOf(bars));
        }
    }

    function showCalendar(bookings) {
        const years = statistics.calendar(bookings);
        const most = Math.max.apply(null, years.flatMap(function (row) {
            return row.months.map(Math.abs);
        }));
        const whole = { decimals: 0 };

        calendar.clear();
        years.forEach(function (row) {
            const line = calendar.add([String(row.year)].concat(row.months.concat(row.total).map(function (value) {
                return value === null ? '' : { value: value, figure: whole };
            })));

            row.months.forEach(function (value, month) {
                if (value) {
                    const cell = line.cells[month + 1];
                    cell.classList.add(value < 0 ? 'transaction-statistics-out' : 'transaction-statistics-in');
                    cell.style.setProperty('--transaction-statistics-part', Math.abs(value) / most);
                    cell.title = amount(value);
                }
            });
        });
    }

    function showLargest(bookings) {
        largest.clear();
        statistics.largest(bookings, data.mostLargest).forEach(function (booking) {
            const code = document.createElement('button');
            code.type = 'button';
            code.className = 'pp-copy';
            code.textContent = booking.code;

            largest.add([
                booking.day,
                booking.type,
                booking.security,
                data.accounts[booking.account],
                amount(booking.amount),
                code,
            ]);
        });
    }

    // ---------------------------------------------------------------- page

    function show() {
        const period = filter.period;
        const bookings = statistics.chosen(data.bookings, {
            groups: data.views[view.value].groups,
            account: account.value === '' ? null : Number(account.value),
            from: period.from,
            to: period.to,
        });
        const found = statistics.summary(bookings);

        part('remark').textContent = data.views[view.value].remark;
        part('nothing').textContent = period.isBackwards ? texts.backwards : texts.nothing;
        part('nothing').hidden = found !== null;
        part('figures').hidden = found === null;
        if (found === null) {
            return;
        }

        part('count').textContent = fields.format(found.count, 0);
        ['total', 'median', 'average', 'largest'].forEach(function (name) {
            part(name).textContent = amount(found[name]);
        });
        showOverTime(bookings, period);
        showSizes(bookings);
        showRhythm(bookings);
        showCalendar(bookings);
        showLargest(bookings);
    }

    filter.addEventListener('input', show);
    [view, account, length, measure].forEach(function (choice) {
        choice.addEventListener('change', show);
    });
    show();
})();
