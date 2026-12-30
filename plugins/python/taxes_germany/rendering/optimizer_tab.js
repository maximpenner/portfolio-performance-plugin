/*
 * The tab "Sale Optimizer": reads the cash, the exemption order and the changes
 * of the prices, has the best sale found by best_sale.js and worked out by
 * sale.js, and writes the results into their places and into the tables. Nothing
 * is calculated here but the simulated price of a share.
 */
(function () {
    'use strict';

    const page = window.ppTaxPage;
    const element = document.querySelector('.tax-optimizer');

    // without shares there is nothing to sell, and the tab has no fields
    if (!element) {
        return;
    }

    const data = page.data;
    const texts = page.texts.optimizer;
    const fields = page.fields;
    const entries = page.entries;
    const entered = fields.entered;
    const saleOf = window.ppTaxSale.saleOf;
    const bestShares = window.ppTaxBestSale.bestShares;
    const wholeShares = window.ppTaxWholeShares.wholeShares;

    function find(selector) {
        return element.querySelector(selector);
    }

    const portfolio = find('select[data-sale="portfolio"]');
    const cash = find('input[data-sale="cash"]');
    const order = find('input[data-sale="order"]');
    const whole = find('button[data-sale="whole"]');
    const market = find('input[data-sale="market"]');
    const marketValue = find('[data-sale="market-value"]');
    const resetMarket = find('button[data-sale="reset-market"]');
    const chosen = find('[data-sale="chosen"]');
    const warning = find('[data-sale="warning"]');
    const verdict = find('[data-sale="verdict"]');

    // how each figure is written
    const PRICE = { decimals: 4, isAmount: true };
    const AMOUNT = { decimals: 2, isAmount: true };
    const GAIN = { decimals: 2, isAmount: true, withPlus: true, isColored: true };

    const PERCENT = 100;
    /** Less than this is written as nothing: half a cent. */
    const NOTHING = 0.005;

    // ------------------------------------------------------------ writing

    /** Shares and percent with the decimals they have, and no zeros behind them. */
    function short(value) {
        return fields.plain(value, 0);
    }

    function write(name, value, figure) {
        page.all('span[data-sale="' + name + '"]:not([data-sale-row])', element).forEach(function (place) {
            fields.show(place, value, figure, data.currency);
        });
    }

    /** An amount of the sale as a cell of a table. */
    function amount(value, figure) {
        return { value: value, figure: figure, currency: data.currency };
    }

    /** The amounts at the end of a line, in the order of the columns. */
    function amountsOf(sold) {
        return [
            amount(sold.proceeds, AMOUNT),
            amount(sold.deducted, AMOUNT),
            amount(sold.gain, GAIN),
            amount(sold.taxable, GAIN),
        ];
    }

    const securityRows = fields.rows(find('[data-sale="securities"] table'));
    const trancheRows = fields.rows(find('[data-sale="tranches"] table'));

    // ------------------------------------------------- prices to simulate

    // of one security: its change in percent; without one it follows the market
    const changes = {};
    // of one security: its line in the table, and the places for its figures by their name
    const lines = {};

    entered.changes = entered.changes || {};

    page.all('input[data-sale="change"]', element).forEach(function (field) {
        const security = field.dataset.saleSecurity;
        const line = field.closest('tr');
        const cells = {};
        page.all('span[data-sale-row]', line).forEach(function (cell) {
            cells[cell.dataset.sale] = cell;
        });
        lines[security] = { row: line, field: field, cells: cells };

        changes[security] = fields.setting({
            field: field,
            button: line.querySelector('button[data-sale="reset-change"]'),
            standard: { value: null, text: '' },
            // a share that is worth nothing cannot be sold
            isValid: (percent) => percent > -PERCENT,
            write: short,
            load: () => entered.changes[security],
            store: function (percent) {
                if (percent === null) {
                    delete entered.changes[security];
                } else {
                    entered.changes[security] = percent;
                }
            },
            changed: update,
        });
    });

    // --------------------------------------------------------- securities

    /** With its sign: "+5 %" */
    function percentText(percent) {
        return (percent > 0 ? '+' : '') + short(percent) + ' %';
    }

    /**
     * A security of the securities account at its simulated price.
     *
     * @param {number} place - of the position in the data
     * @returns {{held: object, price: (number|null), sold: (object|null)}} price in the currency of the
     *        security; sold as sale.js takes a position, in the currency of the file, null if a figure for it is
     *        missing
     */
    function simulated(place) {
        const held = data.positions[place];
        const own = changes[held.security]().value;
        const change = own === null ? Number(market.value) : own;
        const price = held.lastPrice === null ? null : held.lastPrice * (1 + change / PERCENT);
        const isComplete = price > 0 && held.rate !== null && held.lots.every((lot) => lot.cost !== null);
        const type = data.types[entries.typeOf(held.security)];
        const carried = page.results().positions[place].lots;

        return {
            held: held,
            price: price,
            sold: !isComplete ? null : {
                price: price * held.rate,
                isCompanyShare: type.isCompanyShare,
                taxedPart: 1 - (type.taxFree || 0),
                tranches: held.lots.map((lot, index) => ({
                    shares: lot.shares,
                    buyPrice: lot.cost,
                    deducted: carried[index].perShare,
                })),
            },
        };
    }

    /** What the bank has taxed so far in the running year, its loss pots and its exemption order. */
    function yearOfSale() {
        const owner = entries.isAbroad(portfolio.value) ? null : portfolio.value;
        const bank = page.results().banks.find((one) => one.portfolio === owner);
        return bank.years.find((year) => year.year === data.year);
    }

    /** The securities of the account at their prices, and what all shares of them would bring. */
    function showSecurities(securities, year) {
        const shown = {};
        securities.forEach(function (security) {
            shown[security.held.security] = security;
        });

        Object.keys(lines).forEach(function (uuid) {
            const security = shown[uuid];
            const line = lines[uuid];

            line.row.hidden = !security;
            line.field.placeholder = short(Number(market.value));
            if (!security) {
                return;
            }

            const everything = security.sold && saleOf([security.sold], [Infinity], 0, year);
            fields.show(line.cells.price, security.price, PRICE, security.held.priceCurrency);
            fields.show(line.cells.value, everything && everything.proceeds, AMOUNT, data.currency);
            fields.show(line.cells.gain, everything && everything.gain, GAIN, data.currency);
        });

        // to be seen while the section is closed
        const count = Object.keys(shown).filter((uuid) => changes[uuid]().value !== null).length;
        chosen.textContent = count === 0 ? '' : page.fill(texts.changed, { count: count });
    }

    // ----------------------------------------------------------- the sale

    /**
     * @param {object|null} sale - of saleOf() in sale.js; null: nothing to show
     * @param {Array<object>} securities - of simulated(), in the order of the sale
     */
    function showSale(sale, securities) {
        write('paidOut', sale && sale.paidOut, AMOUNT);
        write('proceeds', sale && sale.proceeds, AMOUNT);
        write('deducted', sale && sale.deducted, AMOUNT);
        write('gain', sale && sale.gain, GAIN);
        write('taxable', sale && sale.taxable, GAIN);
        write('tax', sale && sale.tax, AMOUNT);
        write('company', sale && sale.company, AMOUNT);
        write('other', sale && sale.other, AMOUNT);
        write('order', sale && sale.order, AMOUNT);

        securityRows.clear();
        trancheRows.clear();
        if (!sale) {
            return;
        }

        sale.positions.forEach(function (position, index) {
            // less than Portfolio Performance stores is no share
            if (short(position.sold) === '0') {
                return;
            }

            const security = securities[index];
            const name = () => page.words(data.names[security.held.security]);

            securityRows.add([
                name(),
                short(position.sold),
                short(position.sold + position.left),
                { value: security.price, figure: PRICE, currency: security.held.priceCurrency },
            ].concat(amountsOf(position)));

            position.parts.forEach(function (part, number) {
                if (short(part.sold) !== '0') {
                    trancheRows.add([
                        name(),
                        String(number + 1),
                        security.held.lots[number].acquired,
                        amount(security.held.lots[number].cost, PRICE),
                        short(part.sold),
                        short(part.left),
                    ].concat(amountsOf(part)));
                }
            });
        });
    }

    /** What kind of sale it is. */
    function verdictOf(sale, rate) {
        const isLossLeft = sale.company + sale.other >= NOTHING;
        const isWithoutTax = rate === 0 && sale.taxed >= NOTHING;
        // if anything else is taxed or covered, no other loss is left than one on stocks
        const stockLoss = isLossLeft ? ' ' + texts.stockLossLeft : '';

        if (sale.tax >= NOTHING || isWithoutTax) {
            return (isWithoutTax ? texts.withoutTax : texts.taxed) + stockLoss;
        }
        if (sale.refund >= NOTHING) {
            return page.fill(texts.refund, { refund: page.amount(sale.refund) });
        }
        if (sale.exempted >= NOTHING) {
            return page.fill(texts.exempted, { exempted: page.amount(sale.exempted) }) + stockLoss;
        }
        return isLossLeft ? texts.atALoss : texts.balanced;
    }

    // ---------------------------------------------------- exemption order

    const readOrder = fields.setting({
        field: order,
        standard: { value: 0, text: '' },
        isValid: (amount) => amount >= 0,
        write: fields.plain,
        load: () => entries.orderOf(yearOfSale().id),
        store: (amount) => entries.setOrder(yearOfSale().id, amount),
        changed: page.refresh,
    });
    // whose amount is in the field
    let bankOfOrder = yearOfSale().id;

    /** Writes the amount of another bank into the field, once this one is chosen. */
    function showOrder(bank) {
        if (bank !== bankOfOrder) {
            const amount = entries.orderOf(bank);

            bankOfOrder = bank;
            order.value = amount === 0 ? '' : fields.plain(amount);
            readOrder();
        }
    }

    // -------------------------------------------------------------- update

    /** The cash in the field: null if it is empty or cannot be read. */
    function needed() {
        const typed = fields.parse(cash.value);
        const isUnreadable = typed !== null && !(typed > 0);

        cash.classList.toggle('pp-invalid', isUnreadable);
        return isUnreadable ? null : typed;
    }

    function isWhole() {
        return whole.getAttribute('aria-pressed') === 'true';
    }

    function update() {
        const rate = entries.taxRate();

        marketValue.textContent = percentText(Number(market.value));
        resetMarket.disabled = Number(market.value) === 0;

        const held = data.positions
            .map((_, place) => place)
            .filter((place) => data.positions[place].portfolio === portfolio.value)
            .map(simulated);
        const year = yearOfSale();
        showOrder(year.id);
        showSecurities(held, year);

        const securities = held.filter((security) => security.sold !== null);
        const positions = securities.map((security) => security.sold);
        // what the reader must know about the figures
        const warnings = [];

        if (securities.length < held.length) {
            const names = held
                .filter((security) => security.sold === null)
                .map((security) => data.names[security.held.security]);
            warnings.push(page.fill(texts.leftOut, { names: names.join(', ') }));
        }

        const wanted = needed();
        let sale = null;
        let kind = wanted === null ? texts.noCash : '';

        if (wanted !== null && positions.length > 0) {
            const best = bestShares(positions, wanted, rate, year);

            if (best === null) {
                sale = saleOf(positions, positions.map(() => Infinity), rate, year);
                warnings.push(page.fill(texts.notEnough, { most: page.amount(sale.paidOut) }));
            } else {
                sale = saleOf(positions, best, rate, year);
                kind = verdictOf(sale, rate);
                if (isWhole()) {
                    sale = saleOf(positions, wholeShares(positions, best, wanted, rate, year), rate, year);
                    kind += ' ' + texts.rounded;
                }
            }
        }

        page.say(warning, warnings.join(' '));
        page.say(verdict, kind);
        showSale(sale, securities);
    }

    // ----------------------------------------------------- what is entered

    // { market: percent, changes: { <security>: percent },
    //   sale: { portfolio: <securities account>, cash: amount, whole: true if only whole shares are sold } }
    const kept = entered.sale || {};

    if (Array.from(portfolio.options).some((option) => option.value === kept.portfolio)) {
        portfolio.value = kept.portfolio;
    }
    if (typeof kept.cash === 'number' && kept.cash > 0) {
        cash.value = fields.plain(kept.cash);
    }
    whole.setAttribute('aria-pressed', String(kept.whole === true));
    if (typeof entered.market === 'number') {
        // the slider keeps to its limits by itself
        market.value = entered.market;
    }

    function remember() {
        const wanted = needed();
        const sale = { portfolio: portfolio.value };

        if (wanted !== null) {
            sale.cash = wanted;
        }
        if (isWhole()) {
            sale.whole = true;
        }
        entered.sale = sale;

        if (Number(market.value) === 0) {
            delete entered.market;
        } else {
            entered.market = Number(market.value);
        }
        fields.keep();
    }

    function rememberAndUpdate() {
        remember();
        update();
    }

    portfolio.addEventListener('change', rememberAndUpdate);

    whole.addEventListener('click', function () {
        whole.setAttribute('aria-pressed', String(!isWhole()));
        rememberAndUpdate();
    });

    // while typing: calculate, and keep what stands there, see pp-fields.js
    cash.addEventListener('input', rememberAndUpdate);

    // when done: show how it was read
    cash.addEventListener('change', function () {
        const wanted = needed();

        if (wanted !== null) {
            cash.value = fields.plain(wanted);
        }
    });

    // while it is dragged only the figures follow: it is let go in any case, and kept then
    market.addEventListener('input', update);
    market.addEventListener('change', rememberAndUpdate);

    resetMarket.addEventListener('click', function () {
        market.value = 0;
        rememberAndUpdate();
    });

    page.show(update);
})();
