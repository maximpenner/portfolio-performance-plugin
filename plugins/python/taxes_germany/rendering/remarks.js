/*
 * The remarks beside the lines of the tabs "Tax Obligations" and "Tax
 * Payments". They change no figure. A bank in a year has a line in both tabs,
 * with one remark: what is typed into the one field is written into the other.
 */
(function () {
    'use strict';

    const page = window.ppTaxPage;

    /** The fields by their line. */
    const places = new Map();
    page.all('[data-tax-remark]').forEach(function (field) {
        const line = field.dataset.taxRemark;
        places.set(line, (places.get(line) || []).concat(field));
    });

    places.forEach(function (fields, line) {
        function write(text) {
            fields.forEach(function (field) {
                field.value = text;
                // a long one is cut off by its field
                field.title = text;
            });
        }

        write(page.entries.remarkOf(line));
        fields.forEach(function (field) {
            field.addEventListener('input', function () {
                page.entries.setRemark(line, field.value);
                page.fields.keep();
                write(field.value);
            });
        });
    });
})();
