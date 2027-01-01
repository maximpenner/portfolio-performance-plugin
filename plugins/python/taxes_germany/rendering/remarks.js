/*
 * The remarks beside the lines of the tabs. They change no figure. Some lines
 * share one remark: a Vorabpauschale has a line in the tab of its name and in
 * "Taxable Events", and the shares of one purchase can have several in "Tranches".
 * What is typed into one field is written into the others.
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
                // the field only shows the first words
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
