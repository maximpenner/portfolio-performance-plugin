/*
 * The gallery of plugins/python/elements_gallery_python, written in JavaScript:
 * every graphical element of plugins/shared/web once, one tab per element,
 * each with the HTML that makes it.
 *
 * It shows that every element can be used from a JavaScript plugin, through
 * the functions of "ppRender" (plugins/shared/javascript/render/elements.js). The data
 * is made up; of the input, the global "ppInput", only the format of numbers,
 * the language and the name of the theme are read. There is nothing to
 * calculate, so the script is rendering only.
 */
(function () {
    'use strict';

    const render = ppRender;
    const format = ppInput.gui.format;

    /** 1234.5 as "1,234.50", with the separators of the user's language */
    function number(value, decimals) {
        const parts = value.toFixed(decimals === undefined ? 2 : decimals).split('.');
        const whole = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, format.groupingSeparator);
        return whole + (parts[1] ? format.decimalSeparator + parts[1] : '');
    }

    /** An element together with the HTML that makes it. */
    function example(title, shown, remark) {
        // read before the element is part of the page: there it fills itself with more
        const source = [].concat(shown).map((node) => node.outerHTML).join('\n').replace(/></g, '>\n<');

        return [
            render.heading(title, 3),
            remark ? render.paragraph(remark, true) : '',
            shown,
            render.details('HTML', render.code(source))
        ].flat();
    }

    // ------------------------------------------------------------- tabs

    function textTab() {
        const link = render.element('a', '', 'link');
        link.href = 'https://www.portfolio-performance.info/';

        return [
            example('Headings', [
                render.heading('Level 1'),
                render.heading('Level 2', 2),
                render.heading('Level 3', 3),
            ]),
            example('Paragraph and link', [
                render.paragraph(['A paragraph of normal text with a ', link, '.']),
                render.paragraph('Muted text for remarks.', true)
            ], 'A link to the internet is opened by the browser of the system, after a question.'),
            example('Gain and loss', render.paragraph([
                render.element('span', 'pp-positive', '+' + number(12.5)),
                ' and ',
                render.element('span', 'pp-negative', '-' + number(3.2))
            ]), 'The colors the user chose in Portfolio Performance for gains and losses.'),
            example('Chip', render.paragraph(['A security ', render.chip('DE0000000001'), ' with a small label.'])),
            example('Code', render.code('first line\n    second line, indented\n<b>shown as typed</b>'))
        ].flat();
    }

    function tilesTab() {
        return example('Tiles', render.tiles([['Entries', 3], ['Sum', number(150) + ' EUR'], ['Year', 2024]]),
            'For the few figures a page leads with. The tiles wrap if the window is narrow.');
    }

    function keyValuesTab() {
        return example('Key and values', render.keyValues([
            ['Security', 'Example AG'],
            ['ISIN', 'DE0000000001'],
            ['Shares', number(10.5, 1)]
        ]), 'For the details of one thing.');
    }

    function noticesTab() {
        return [
            example('Information', render.notice('An information.')),
            example('Warning', render.notice('A warning.', 'warning')),
            example('Error', render.notice('An error.', 'error'))
        ].flat();
    }

    function panelTab() {
        const clicks = render.element('span', 'pp-muted', '');
        const button = render.button('A button');
        let count = 0;
        button.addEventListener('click', () => {
            count += 1;
            clicks.textContent = ' clicked ' + count + ' times';
        });

        return [
            example('Panel', render.panel([
                render.heading('Example AG', 3),
                render.paragraph('A box around content that belongs together.')
            ])),
            example('Section', [
                render.section(['Closed section', render.chip('3 entries')],
                    render.paragraph('Shown after a click on the line.')),
                render.section('Open section', render.paragraph('A click on the line hides this text.'), true)
            ], 'A box that opens and closes with a click on its line. Sections can be put into sections.'),
            example('Button', render.paragraph([button, clicks]),
                'What a click does is up to the plugin. This one counts.'),
            example('Text to copy', render.paragraph(['A reference: ', render.copyText('ppta-3f9a2c71')]),
                'A click puts the text on the clipboard. The button is green for a moment, or red if that failed.')
        ].flat();
    }

    function inputTab() {
        return [
            example('Input', render.paragraph(render.textInput({ placeholder: 'Any text' })),
                'Reading the field and reacting to it is up to the plugin.'),
            example('Input for numbers', render.paragraph(render.textInput({ numeric: true, placeholder: number(0) }))),
            example('Input marked as wrong',
                render.paragraph(render.textInput({ numeric: true, invalid: true, value: '12,,5' }))),
            example('Input for a long text', render.paragraph(render.longTextInput('Remark',
                { value: 'The field shows the first words.\nThe button shows all of it in a window.' })),
                'What is typed into the window is in the field at once. The plugin only reads the field.'),
            example('Select', render.paragraph(render.select([['a', 'First entry'], ['b', 'Second entry']], 'b'))),
            example('Slider', render.paragraph(render.slider(0, -80, 80)),
                'It shows no figure: a script of the plugin writes the value next to it.'),
            example('Fields with name and remark', render.fields([
                ['gallery-amount', 'Amount', render.textInput({ numeric: true, placeholder: number(0) }),
                    'A remark says what the field means.'],
                ['gallery-currency', 'Currency', render.textInput({ value: 'EUR' }), ''],
                ['gallery-kind', 'Kind', render.select([['a', 'First entry'], ['b', 'Second entry']]),
                    'All fields have one width.']
            ]), 'The name, the field and the remark of each field, in three columns.'),
            example('Time filter', render.periodFilter('2024-01-02', '2024-11-20'),
                'The two ends of a period, each a day and a time. The fields are red if the period ends before it '
                + 'begins, and the button goes back to the first period. A script of the plugin reads the period '
                + 'and shows what is in it.')
        ].flat();
    }

    function tableTab() {
        const columns = [{ label: 'Year' }, { label: 'Security' }, { label: 'Amount', numeric: true }];
        const entries = [['2024', 'Sample Inc.', 49.75], ['2023', 'Example AG', 100.25], ['2022', 'Demo SE', 1075.5]];
        const rows = entries.map(([year, name, amount]) => [year, name, number(amount) + ' EUR']);
        const sortedRows = entries.map(([year, name, amount]) =>
            [year, name, { content: number(amount) + ' EUR', sort: amount }]);

        return [
            example('Table', render.table(columns, rows),
                'Columns of numbers are right-aligned, with digits of equal width.'),
            example('Table with a total', render.table(columns, rows, ['Total', '', number(1225.5) + ' EUR'])),
            example('Table that can be sorted', render.table(columns, sortedRows, undefined, true),
                'A click on a heading sorts the rows by that column: upwards, with the next click downwards, and '
                + 'the third click puts them back. The amounts carry their number, as their text does not sort '
                + 'by size.')
        ].flat();
    }

    function tabsTab() {
        return [
            example('Tabs', render.tabs([
                ['First', render.paragraph('Content of the first tab.')],
                ['Second', render.paragraph('Content of the second tab.')],
                ['Third', render.paragraph('Content of the third tab.')]
            ]), 'Switch with the mouse or, once a tab has the focus, with the arrow keys. Tabs can be inside tabs.'),
            example('Tabs in groups', render.tabs([
                ['Overview', render.paragraph('A tab that stands for itself.')],
                ['Accounts', render.paragraph('The first tab of the group.'), 'Setup'],
                ['Rates', render.paragraph('The second tab of the group.'), 'Setup'],
                ['Sales', render.paragraph('The first tab of another group.'), 'Results'],
                ['Totals', render.paragraph('The second tab of another group.'), 'Results']
            ]), 'Tabs that follow each other with the same group stand under its name.')
        ].flat();
    }

    function dialogTab() {
        const columns = [{ label: 'Year' }, { label: 'Dividend', numeric: true }];
        const rows = [['2024', number(45) + ' EUR'], ['2023', number(40) + ' EUR']];

        return example('Dialog', render.dialog('Show the details', 'Details of Example AG', [
            render.paragraph('Content that is needed only now and then, and that would be in the way in the page.'),
            render.table(columns, rows)
        ]), 'A button that shows its content in a window above the page. The window is closed with its button '
            + 'or with a click beside it.');
    }

    function timelineTab() {
        // close together at the start, so that they collapse into a number
        const days = ['2024-01-02', '2024-01-03', '2024-01-05', '2024-06-01', '2024-11-20'];

        return example('Timeline', render.timeline({
            locale: ppInput.gui.locale,
            groups: [
                { id: 'a', label: 'First row', color: 'green' },
                { id: 'b', label: 'Second row', color: 'orange' }
            ],
            items: days.map((day, index) => ({
                id: String(index),
                group: index < 4 ? 'a' : 'b',
                start: day + 'T00:00:00',
                label: 'Entry ' + (index + 1),
                when: day,
                title: 'Entry ' + (index + 1),
                details: [['Date', day], ['Number', String(index + 1)]]
            }))
        }), 'Zoom with the mouse wheel or the buttons, drag to move. A circle shows how many entries are '
            + 'at its place; hover over it to list them, click it for the details.');
    }

    function chartTab() {
        const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
        const years = ['2020', '2021', '2022', '2023', '2024'];
        const kinds = ['Equity funds', 'Bond funds', 'Shares', 'Cash', 'Commodities'];

        const portfolio = {
            label: 'Portfolio',
            values: [10000, 10350, 10120, 10800, 11240, 11010, 11630, 12050, 11780, 12400, 12910, 13260]
        };
        const benchmark = {
            label: 'Benchmark',
            values: [10000, 10210, 10090, 10480, 10760, 10690, 11020, 11310, 11200, 11540, 11870, 12080]
        };
        const shares = {
            label: 'Shares (right axis)',
            values: [52.1, 53, 53, 55.4, 57.9, 57.9, 58.8, 60.2, 60.2, 62.5, 63.1, 64],
            axis: 'right'
        };
        const dividends = { label: 'Dividends', values: [310.5, 365, 402.25, 455.8, 520] };
        const interest = { label: 'Interest', values: [12, 4.5, 9.75, 88.4, 131.2] };
        const fees = { label: 'Fees', values: [45, 38.5, 52, 41, 36.9] };
        const allocation = { label: 'Value', values: [42500, 18300, 9800, 6400, 3000] };

        function draw(type, title, categories, series, options) {
            return render.chart(Object.assign({
                type: type,
                title: title,
                categories: categories,
                series: series,
                unit: 'EUR',
                format: format,
                height: 260
            }, options));
        }

        // what the two axes show; the element adds the unit to the one of the values
        const byMonth = { xLabel: 'Month', yLabel: 'Value' };
        const byYear = { xLabel: 'Year', yLabel: 'Amount' };

        return [
            example('Line', draw('line', 'Value during the year', months, [portfolio, benchmark], byMonth),
                'Hover over the chart for the values. The button below it shows the same figures as a table. '
                + 'Dragging with the left mouse button zooms in, with the middle one it moves, and a right click shows '
                + 'all again. '
                + 'The colors of the series are picked by the element, in a fixed order. '
                + 'Each axis says what it shows, and in which unit.'),
            example('Line with a wash of color',
                draw('line', 'Value during the year', months, [portfolio], Object.assign({ filled: true }, byMonth)),
                'A single series needs no legend: the title says what is drawn.'),
            example('Line with marks',
                draw('line', 'Value during the year', months, [portfolio, benchmark], Object.assign({
                    marks: [
                        { series: 0, at: 4, text: 'Highest value before the summer' },
                        { series: 1, at: 7.5, text: 'Between two months' }
                    ]
                }, byMonth)),
                'An arrow points at a point of a line. The element puts the text where it covers no line.'),
            example('Line with distances',
                draw('line', 'Value during the year', months, [portfolio], Object.assign({
                    lines: [
                        {
                            from: { at: 4, value: 11240 },
                            to: { at: 5.6, value: 11240 },
                            text: 'Until it was reached again',
                            arrow: 'both'
                        },
                        { from: { at: 7, value: 12050 }, to: { at: 8, value: 12050 }, dashed: true },
                        {
                            from: { at: 8, value: 12050 },
                            to: { at: 8, value: 11780 },
                            text: 'A fall of 270 EUR',
                            arrow: 'end'
                        }
                    ]
                }, byMonth)),
                'Straight lines between two places, for how long or how far down something was. If the text finds no '
                + 'room next to its line, it stands further away, with an arrow.'),
            example('Line with an axis on the right',
                draw('line', 'Value and number of shares', months, [portfolio, shares], Object.assign({
                    rightAxis: { label: 'Shares held', decimals: 1 }
                }, byMonth)),
                'For two measures of different size. The right axis reaches from the lowest to the highest value '
                + 'of its lines, with some room below and above. The name of a line should say that it belongs there.'),
            example('Bars', draw('bar', 'Income per year', years, [dividends, interest], byYear)),
            example('Stacked bars',
                draw('bar', 'Per year, added up', years, [dividends, interest, fees],
                    Object.assign({ stacked: true }, byYear)),
                'For parts that add up to a total.'),
            example('Doughnut', draw('doughnut', 'Assets by kind', kinds, [allocation], { decimals: 0 })),
            example('Pie', draw('pie', 'Three kinds', kinds.slice(0, 3),
                [{ label: 'Value', values: allocation.values.slice(0, 3) }], { decimals: 0 }),
                'For a few parts of one whole.')
        ].flat();
    }

    function sankeyTab() {
        function block(id, column, group, label, value, color) {
            return { id: id, column: column, group: group, label: label, value: value, color: color, trace: label };
        }

        const blocks = [
            block('a0', 0, 'First group', 'Example AG', 4000, 'blue'),
            block('b0', 0, 'First group', 'Example ETF', 6000, 'orange'),
            block('a1', 1, 'First group', 'Example AG', 5200, 'blue'),
            block('b1', 1, 'First group', 'Example ETF', 3500, 'orange'),
            block('c1', 1, 'Second group', 'Example ETF', 3500, 'orange'),
            block('b2', 2, 'First group', 'Example ETF', 5600, 'orange'),
            block('c2', 2, 'Second group', 'Example ETF', 4200, 'orange')
        ];
        const bands = [
            { to: 'a0', end: 4000 },
            { to: 'b0', end: 6000 },
            { from: 'a0', to: 'a1', start: 4000, end: 5200 },
            { from: 'b0', to: 'b1', start: 3000, end: 3500 },
            { from: 'b0', to: 'c1', start: 3000, end: 3500 },
            { from: 'a1', start: 5200 },
            { from: 'b1', to: 'b2', start: 3500, end: 4200 },
            { to: 'b2', end: 1400 },
            { from: 'c1', to: 'c2', start: 3500, end: 4200 }
        ].map((band) => {
            const at = blocks.find((entry) => entry.id === (band.from || band.to));
            return Object.assign({ label: at.label, color: at.color, trace: at.trace }, band);
        });

        return example('Sankey diagram', render.sankey({
            title: 'Value at the end of each year',
            columns: ['2022', '2023', '2024'],
            blocks: blocks,
            bands: bands,
            legend: [{ label: 'Example AG', color: 'blue' }, { label: 'Example ETF', color: 'orange' }],
            unit: 'EUR',
            decimals: 0,
            format: format
        }), 'A band can become wider or narrower on its way, and one without a block at an end fades in or out. '
            + 'Hovering shows the details and brings out everything that belongs together. The button below the '
            + 'diagram shows the values as a table.');
    }

    // ------------------------------------------------------------- page

    document.body.append(
        render.paragraph('All graphical elements of plugins/shared/web with made-up data, built by a JavaScript '
            + 'plugin. The HTML of each element is shown below it. Current theme: ' + ppInput.gui.theme + '.', true),
        render.tabs([
            ['Text', textTab()],
            ['Tiles', tilesTab()],
            ['Key and values', keyValuesTab()],
            ['Notices', noticesTab()],
            ['Panel and button', panelTab()],
            ['Input, select and slider', inputTab()],
            ['Table', tableTab()],
            ['Tabs', tabsTab()],
            ['Dialog', dialogTab()],
            ['Timeline', timelineTab()],
            ['Charts', chartTab()],
            ['Sankey diagram', sankeyTab()]
        ])
    );
})();
