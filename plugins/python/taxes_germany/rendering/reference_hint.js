/*
 * While the pointer is on the reference of a transaction: everything about the
 * transaction, in a box beside it. The same for a reference that is typed into
 * a field.
 */
(function () {
    'use strict';

    const page = window.ppTaxPage;

    /** Not the one in the window of a payment, a value of a <dl>: everything stands above it already. */
    const REFERENCES = ':not(dd) > .pp-copy, [data-part="reference"]';

    /** Pixels between the reference and the box, and between the box and the edge of the window. */
    const GAP = 6;

    const box = document.createElement('dl');
    box.className = 'pp-key-values tax-hint';
    box.hidden = true;

    function hide() {
        box.hidden = true;
    }

    /** Below the element, or above it if there is no room. */
    function place(element) {
        // a window of the page is in front of everything that is not part of it
        (element.closest('dialog') || document.body).append(box);
        box.hidden = false;

        const target = element.getBoundingClientRect();
        const below = target.bottom + GAP;
        const top = below + box.offsetHeight + GAP <= window.innerHeight ? below : target.top - GAP - box.offsetHeight;
        const left = Math.min(target.left, window.innerWidth - GAP - box.offsetWidth);

        box.style.top = Math.max(GAP, top) + 'px';
        box.style.left = Math.max(GAP, left) + 'px';
    }

    function show(event) {
        const element = event.target instanceof Element ? event.target.closest(REFERENCES) : null;
        const payment = element ? page.paymentOf(element.value || element.textContent) : undefined;

        if (payment) {
            // without the reference itself, the line to copy
            box.replaceChildren(...page.keyValues(payment.details.filter((line) => line.length === 2)));
            place(element);
        } else {
            hide();
        }
    }

    // the browser would show it in front of the box
    page.all('.pp-copy').forEach((reference) => reference.removeAttribute('title'));

    document.addEventListener('mouseover', show);
    document.addEventListener('input', show);

    document.documentElement.addEventListener('mouseleave', hide);
    document.addEventListener('focusout', hide);
    // the reference moves, the box would not
    document.addEventListener('scroll', hide, true);
    page.show(hide);
})();
