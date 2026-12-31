/*
 * <pp-period>: the time filter, a box with the two ends of a period.
 *
 *   <pp-period from="2018-01-02" to="2024-07-15"></pp-period>
 *
 * - "from" and "to": the days the fields start with, all of both included;
 *   without them the fields are empty, and there is no limit
 * - a button puts both ends back to these days, so they are the longest period
 *   there is
 * - each end is a day, with the calendar of the browser, and a time, which is
 *   typed as "09:30"
 * - the fields are red if the period ends before it begins, and a time is if
 *   it cannot be read; then all of its day is included
 *
 * What the filter does is up to a script of the page. It listens for "input",
 * which is sent whenever something is entered or the button is clicked, and
 * reads:
 *
 *   element.period    // { from: "2018-01-02T00:00", to: "2024-07-15T23:59", isBackwards: false }
 *
 * An end without a limit is an empty text. Both minutes belong to the period.
 *
 * A script can also put other days into the fields, all of both included. It
 * did so itself, so no "input" is sent:
 *
 *   element.show("2020-01-01", "2020-12-31")
 *
 * Needs pp-elements (script and style), pp-period-times.js and pp-period.css.
 * Include this file at the end of <body>.
 */
(function () {
    'use strict';

    const times = window.ppPeriodTimes;

    const NAME = 'Time Filter';
    const FROM = { name: 'From', hint: 'Starts with the earliest transaction. Enter a time like 09:30.' };
    const TO = { name: 'To', hint: 'Ends with the latest transaction. This minute is included.' };
    const MAXIMIZE = { name: 'Maximize time range', hint: 'From the earliest to the latest transaction.' };

    // four digits for the year; without it, some browsers have room for six
    const LAST_DAY = '9999-12-31';

    // a page can have more than one filter, and an id only once
    let count = 0;

    function create(tag, className, text) {
        const element = document.createElement(tag);
        if (className) {
            element.className = className;
        }
        if (text !== undefined) {
            element.textContent = text;
        }
        return element;
    }

    /**
     * One end of the period.
     *
     * @param {{name: string, hint: string}} texts
     * @param {string} firstDay - what the field for the day starts with, can be empty
     * @param {string} allDay - the time with which all of a day is included; the field is empty without a day
     * @param {function(string, string): string} join - startOf or endOf
     */
    function momentOf(texts, firstDay, allDay, join) {
        const day = create('input', 'pp-input');
        day.type = 'date';
        day.max = LAST_DAY;
        day.id = 'pp-period-' + (++count);
        day.setAttribute('aria-label', texts.name + ', day');

        const time = create('input', 'pp-input');
        time.type = 'text';
        time.placeholder = firstDay ? allDay : '';
        time.setAttribute('aria-label', texts.name + ', time');

        function show(shownDay) {
            day.value = shownDay;
            time.value = shownDay ? allDay : '';
        }

        function reset() {
            show(firstDay);
        }
        reset();

        const label = create('label', '', texts.name);
        label.htmlFor = day.id;
        const both = create('div', 'pp-period-moment');
        both.append(day, time);

        return {
            nodes: [label, both, create('span', 'pp-field-hint', texts.hint)],
            show: show,
            reset: reset,
            value: function () {
                return join(day.value, times.timeOf(time.value));
            },
            mark: function (isWrong) {
                const isRead = time.value.trim() === '' || times.timeOf(time.value) !== '';
                day.classList.toggle('pp-invalid', isWrong);
                time.classList.toggle('pp-invalid', isWrong || !isRead);
            },
        };
    }

    class PpPeriod extends HTMLElement {
        connectedCallback() {
            if (this.from) {
                return;
            }

            this.from = momentOf(FROM, this.getAttribute('from') || '', times.FIRST_MINUTE, times.startOf);
            this.to = momentOf(TO, this.getAttribute('to') || '', times.LAST_MINUTE, times.endOf);

            const maximize = create('button', 'pp-button', MAXIMIZE.name);
            maximize.type = 'button';
            maximize.addEventListener('click', () => this.maximize());

            const fields = create('div', 'pp-fields');
            fields.append(...this.from.nodes, ...this.to.nodes,
                // below the fields: the column of the names stays empty
                create('span'), maximize, create('span', 'pp-field-hint', MAXIMIZE.hint));
            const box = create('fieldset', 'pp-panel');
            box.append(create('legend', '', NAME), fields);
            this.appendChild(box);

            this.addEventListener('input', this.mark);
            this.mark();
        }

        get period() {
            const from = this.from.value();
            const to = this.to.value();
            return { from: from, to: to, isBackwards: times.isBackwards(from, to) };
        }

        /** Other days, "2020-01-01", all of both included. */
        show(from, to) {
            this.from.show(from);
            this.to.show(to);
            this.mark();
        }

        /** Both ends as at first, and the page is told like after an entry. */
        maximize() {
            this.from.reset();
            this.to.reset();
            this.dispatchEvent(new Event('input', { bubbles: true }));
        }

        mark() {
            const isBackwards = this.period.isBackwards;
            this.from.mark(isBackwards);
            this.to.mark(isBackwards);
        }
    }

    customElements.define('pp-period', PpPeriod);
})();
