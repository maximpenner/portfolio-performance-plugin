/*
 * The fields of payment_form.py that assign a payment to a Vorabpauschale:
 *
 *   window.ppTaxPaymentForm(place, 'reference', function (text, amount) { ... });
 */
window.ppTaxPaymentForm = (function () {
    'use strict';

    const page = window.ppTaxPage;

    /**
     * @param {Element} place - has the field with this name, the field "amount", the button "add" and the place
     *        "message"
     * @param {string} name - of the field that says which payment, or what it was for
     * @param {function(string, (number|null)): string} add - gets what stands in this field and the amount, null if
     *        there is none; returns what is wrong, or an empty text after it has changed the entries
     */
    return function (place, name, add) {
        const field = page.inside(place, name);
        const amount = page.inside(place, 'amount');
        const message = page.inside(place, 'message');

        /** @returns {string} what is wrong; empty if it was added */
        function added() {
            const typed = page.fields.parse(amount.value, true);
            const isUnreadable = Number.isNaN(typed);

            amount.classList.toggle('pp-invalid', isUnreadable);
            return isUnreadable ? page.texts.noAmount : add(field.value.trim(), typed);
        }

        function send() {
            const problem = added();

            message.textContent = problem;
            if (problem === '') {
                page.changed();
                // one frame later: emptied in the same step, WebKit does not draw again what the new line moves down
                requestAnimationFrame(function () {
                    field.value = '';
                    amount.value = '';
                });
            }
        }

        page.inside(place, 'add').addEventListener('click', send);
        [field, amount].forEach(function (input) {
            input.addEventListener('input', function () {
                amount.classList.remove('pp-invalid');
                message.textContent = '';
            });
            input.addEventListener('keydown', function (event) {
                if (event.key === 'Enter') {
                    send();
                }
            });
        });
    };
})();
