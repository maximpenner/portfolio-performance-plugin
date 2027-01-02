# Graphical elements for plugin pages

HTML, CSS and JavaScript only, so plugins in any language can use them: a
plugin prints the tags below and puts the files of this folder into its page.
`plugins/shared/python/render` does both for Python plugins. For JavaScript
plugins, Portfolio Performance puts the files into the page if the `plugin.json`
of the plugin says `"uses_shared": true`. No plugin has to use them.
The page behind **Plugins** in Portfolio Performance is made with
`pp-elements.css` and `pp-elements.js` as well.

To see all elements, open the plugin `elements_gallery_python` in Portfolio
Performance: one tab per element, and below every example the HTML that makes
it. `elements_gallery_javascript` builds the same page with the JavaScript
library.

The libraries offer one function per element, with the same names and the
same meaning in every language:

| Element | Python (`render`) | JavaScript (`ppRender`) |
|---|---|---|
| heading, paragraph | `heading`, `paragraph` | `heading`, `paragraph` |
| small label | `chip` | `chip` |
| tiles | `tiles` | `tiles` |
| key and values | `key_values` | `keyValues` |
| notice | `notice` | `notice` |
| panel, button | `panel`, `button` | `panel`, `button` |
| section | `section` | `section` |
| input, select, slider, fields with name and remark | `text_input`, `select`, `slider`, `fields` | `textInput`, `select`, `slider`, `fields` |
| input for a long text | `long_text_input` | `longTextInput` |
| time filter | `period_filter` | `periodFilter` |
| text to copy | `copy_text` | `copyText` |
| code, details | `code`, `details` | `code`, `details` |
| table | `table`, `Cell` | `table` |
| tabs | `tabs` | `tabs` |
| dialog | `dialog` | `dialog` |
| timeline | `timeline` | `timeline` |
| chart | `chart` | `chart` |
| Sankey diagram | `sankey` | `sankey` |

A plugin in another language writes the HTML below itself.

## What a page remembers

`pp-elements.js` keeps how the page looked when it was left and puts it back
when the plugin is opened again: the tab that was shown, the `<details>` that
were open (sections included), and the column and direction each
`pp-sortable` table was sorted by. A plugin does nothing for it. Portfolio
Performance keeps this in memory while the file stays open; outside it, a
page starts as it is written. See "Keeping how a page looks" in
[docs/api/plugin.md](../../../docs/api/plugin.md#keeping-how-a-page-looks).

## Files

| File | Needed for |
|---|---|
| `pp-elements.css` | every page |
| `pp-elements.js` | `<pp-tabs>`, `<pp-dialog>`, `<pp-long-text>`, a table that can be sorted, a text to copy; the names of the [colors](#colors) for the timeline, the chart and the Sankey diagram |
| `pp-timeline.css`, `pp-timeline.js` | `<pp-timeline>` |
| `vendor/vis-timeline/` | `<pp-timeline>`; third-party, see its `README.md` |
| `pp-chart.css`, `pp-chart.js`, `pp-chart-range.js` | `<pp-chart>` |
| `vendor/chart.js/`, `vendor/chartjs-plugin-zoom/` | `<pp-chart>`; third-party, see the `README.md` in each |
| `pp-sankey.css`, `pp-sankey.js`, `pp-sankey-layout.js`, `pp-sankey-order.js` | `<pp-sankey>` |
| `vendor/d3-sankey/`, `vendor/d3-array/` | `<pp-sankey>`; third-party, see the `README.md` in each |
| `pp-period.css`, `pp-period.js`, `pp-period-times.js` | `<pp-period>` |
| `pp-fields.js` | no element: fields whose figures the page follows while they are typed, see [Input, select and slider](#input-select-and-slider) |
| `vendor/fuse.js/` | no element: a search for text that is nearly what was typed, called by the script of a JavaScript plugin; third-party, see its `README.md` |

Order in the page:

1. Styles in `<head>`: `pp-elements.css`,
   `vendor/vis-timeline/vis-timeline-graph2d.min.css`, `pp-timeline.css`,
   `pp-chart.css`, `pp-sankey.css`, `pp-period.css`.
2. Scripts at the end of `<body>`, after the elements they act on:
   `pp-elements.js`, `vendor/vis-timeline/vis-timeline-graph2d.min.js`,
   `pp-timeline.js`, `vendor/chart.js/chart.umd.min.js`,
   `vendor/chartjs-plugin-zoom/chartjs-plugin-zoom.min.js`,
   `pp-chart-range.js`, `pp-chart.js`, `vendor/d3-array/d3-array.min.js`,
   `vendor/d3-sankey/d3-sankey.min.js`, `pp-sankey-layout.js`,
   `pp-sankey-order.js`, `pp-sankey.js`, `pp-period-times.js`, `pp-period.js`.

`pp-timeline.css` must come after the style of vis-timeline, whose colors it
replaces. `pp-timeline.js` and `pp-chart.js` must come after the script of
their library, `pp-chart.js` also after `pp-chart-range.js`, and `pp-period.js`
after `pp-period-times.js`. The plugin for zooming must come after Chart.js,
d3-sankey after d3-array, and `pp-sankey.js` after both and after
`pp-sankey-layout.js` and `pp-sankey-order.js`.

Leave out the files of an element the page does not have: the vis-timeline
script alone is about 530 kB, the ones for the chart about 250 kB, and the ones
for the Sankey diagram about 20 kB.

A page that calls Fuse.js needs `vendor/fuse.js/fuse.global.js` as well,
before the script that calls it, and a page that calls `ppFields`
needs `pp-fields.js`.

`assets.json` holds this list in a form programs can read: the files every
page needs, and under `elements` the files needed only for a certain element.
The Python library and Portfolio Performance both read it. A new file of an
element must be added there.

The Python library adds the files of an element if its tag is in the page.
For a JavaScript plugin, Portfolio Performance looks at the text of the
script instead: the files are added if it contains the name of the tag or one
of the texts in `mentionedAs`, which are the calls of the JavaScript library
(`.timeline(`, `.chart(`, `.sankey(`, `.periodFilter(`).

The entries `pp-fields` and `fuse.js` under `elements` are not elements and
have no tag. They are libraries, added by what a script calls: Portfolio
Performance adds one to the page of a JavaScript plugin whose script
contains its text in `mentionedAs` (`ppFields(`, `new Fuse(`), and the Python
library adds one if a script of the plugin itself, handed to `page()`,
contains it.

Put the content of the files into `<style>` and `<script>` elements, as the
Python library does. The page then needs no other file and nothing from the
internet.

## Theme

Portfolio Performance adds its theme to every plugin page as CSS custom
properties. The elements read them, so they follow the light and the dark
theme without anything to do in the plugin.

The properties and their meaning are listed in
[docs/api/input.md](../../../docs/api/input.md#colors-and-font), because every page has them, also
one without these elements.

Outside Portfolio Performance, for example in a normal browser, the
properties are missing and the elements fall back to the light theme.

The colors of gains, losses and errors are toned down: they keep the hue and
the lightness of the property, but are less strong. The dark theme of
Portfolio Performance has them glaring.

### Colors

The rows of a timeline and the series of a chart take their colors from one
palette. It is in `pp-elements.css` and the same in both themes:

| Name | In a style sheet | Color |
|---|---|---|
| `blue` | `var(--ppe-blue)` | `#4d8bce` |
| `orange` | `var(--ppe-orange)` | `#c77d3f` |
| `purple` | `var(--ppe-purple)` | `#a989d9` |
| `green` | `var(--ppe-green)` | `#559a58` |
| `pink` | `var(--ppe-pink)` | `#d47ba3` |
| `yellow` | `var(--ppe-yellow)` | `#a6821b` |
| `teal` | `var(--ppe-teal)` | `#25b1ab` |
| `red` | `var(--ppe-red)` | `#c66864` |
| `gray` | `var(--ppe-gray)` | `#8f979e` |

A plugin gives the name, so that every page has the same colors and a change
of the palette reaches all of them. `#rrggbb` is possible too. The colors are
calm, dark text is readable on each of them, and in this order neighbors stay
apart for readers with a color vision deficiency.

## Elements

### Text

`<h1>` to `<h3>`, `<p>` and `<a>` are styled directly.

| Class | Effect |
|---|---|
| `pp-muted` | secondary text |
| `pp-positive`, `pp-negative` | color of a gain or loss |
| `pp-chip` | small rounded label |

### Tabs

```html
<pp-tabs>
  <pp-tab label="First">...</pp-tab>
  <pp-tab label="Second" selected>...</pp-tab>
</pp-tabs>
```

The first tab is shown unless another one has `selected`. Each time a tab
becomes visible, a `pp-tab-shown` event is fired on it.

Many tabs can be grouped: tabs that follow each other with the same `group`
stand under its name, and a line separates the groups. A tab without `group`
stands for itself.

```html
<pp-tabs>
  <pp-tab label="Overview">...</pp-tab>
  <pp-tab label="Accounts" group="Setup">...</pp-tab>
  <pp-tab label="Rates" group="Setup">...</pp-tab>
</pp-tabs>
```

### Dialog

A button. A click on it shows the content of the element in a window above
the page. The page behind the window cannot be used until it is closed: with
its button or with a click beside it. In a browser Escape closes it as well;
in Portfolio Performance that key did not reach the page when it was tried
(on Linux).

```html
<pp-dialog label="Show the details" heading="Details of Example AG">
  <p>...</p>
</pp-dialog>
```

| Attribute | Meaning |
|---|---|
| `label` | text of the button; the heading if not given |
| `heading` | heading of the window |
| `close-label` | optional; replaces the English text `Close` of the button that closes the window |

- The element is as large as its button and fits into a line of text or a
  cell of a table. Do not put it into a `<p>` if its content has paragraphs
  or tables of its own: a paragraph cannot contain them.
- The window is moved to the end of the page, so it is written like the page
  and not like the place of its button.
- A script of the plugin can open the window too, with `show()` of the
  element. Several buttons can so share one window: hide the element with the
  attribute `hidden`, because its own button is then not needed.
- Each time the window is shown, a `pp-tab-shown` event is fired on it.
- While the window is shown, the scroll bars of the page behind it are
  hidden: Portfolio Performance on Linux would draw them on top of it.

### Table

```html
<table class="pp-table">
  <thead><tr><th>Year</th><th class="pp-number">Sum</th></tr></thead>
  <tbody><tr><td>2024</td><td class="pp-number">12.50</td></tr></tbody>
  <tfoot><tr><td>Total</td><td class="pp-number">12.50</td></tr></tfoot>
</table>
```

`pp-number` aligns a column to the right. `<tfoot>` is optional. A line
separates each column from the next.

#### A table that can be sorted

```html
<table class="pp-table pp-sortable">
  <thead><tr><th>Date</th><th>Security</th><th class="pp-number">Sum</th></tr></thead>
  <tbody>
    <tr>
      <td data-sort="2024-03-09T14:05:00">03/09/2024 14:05</td>
      <td>Example AG</td>
      <td class="pp-number" data-sort="1234.5">1,234.50 EUR</td>
    </tr>
  </tbody>
</table>
```

With `pp-sortable`, every heading gets two arrows, and a click on it sorts
the rows of the body by that column: upwards, with the next click downwards,
and the third click puts the rows back as they were. The arrow of the
direction shows which column the table is sorted by. The row in `<tfoot>`
stays where it is.

- A column is sorted as numbers if every cell of it holds one, else as text:
  in the order of the language, without regard to upper and lower case, and
  with `2` before `10`.
- `data-sort` on a cell is what it is sorted by instead of its text. A date
  and a figure need it, because they are written for the reader: a number
  with a point and nothing else (`1234.5`), a date in ISO format. The
  libraries write it for a cell given with its value: `Cell(content, sort)`
  in Python, `{ content, sort }` in JavaScript.
- A cell without text, or with an empty `data-sort`, comes last in both
  directions. Rows with the same value keep the order they had.
- The headings react to the mouse only, not to the keyboard.

Before the rows are sorted, a `pp-sort` event is fired on the table. Its
`detail` has the `column`, counted from 0, and the `direction`:
`ascending`, `descending` or `none`. A script that calls `preventDefault()`
on it sorts the table itself: the arrows are set, the rows are left alone.
That is for a table that holds only a part of its rows, like the one of the
plugin `fuzzy_search`.

### Tiles

```html
<div class="pp-tiles">
  <div class="pp-tile">
    <div class="pp-tile-label">Transactions</div>
    <div class="pp-tile-value">102</div>
  </div>
</div>
```

### Key and values

```html
<dl class="pp-key-values">
  <dt>ISIN</dt><dd>DE0000000001</dd>
</dl>
```

### Notice, panel, button, text to copy

```html
<div class="pp-notice pp-notice-info">...</div>     <!-- or -warning, -error -->
<div class="pp-panel">...</div>
<button type="button" class="pp-button">...</button>
<button type="button" class="pp-copy" title="Click to copy">ppta-3f9a2c71</button>
```

A button only looks the part: what a click does is up to a script of the
plugin. A button that stays pressed has `aria-pressed`: with `true` it is drawn
in color and with a check mark, and the script sets the attribute. A button with
the attribute `disabled` is drawn paler.

A click on a `pp-copy` puts its text on the clipboard. `pp-elements.js` does
that, also for a button that a script adds later. The button is green for a
moment, or red if the browser did not copy.

### Section

A box with a line of its own at the top. A click on the line shows or hides
the content. Sections can be put into sections.

```html
<details class="pp-section">            <!-- with the attribute open: shown from the start -->
  <summary>Name <span class="pp-chip">3 entries</span></summary>
  <div class="pp-section-content">...</div>
</details>
```

Behind the name, a `pp-chip` or a `pp-muted` text is set apart from it.

### Code and details

```html
<pre class="pp-code">text as it is typed</pre>
<details class="pp-details">
  <summary>More</summary>
  ...
</details>
```

`pp-code` keeps line breaks and uses a font of equal width. The content of
`<details>` is shown after a click on its summary, or from the start with the
attribute `open`.

### Input, select and slider

```html
<input type="text" class="pp-input pp-number" placeholder="0.00">
<select class="pp-select">
  <option value="a" selected>First</option>
  <option value="b">Second</option>
</select>
<input type="range" class="pp-slider" min="-80" max="80" step="1" value="0">
```

`pp-number` aligns the text of an input to the right; `pp-invalid` marks it
red, and `pp-entered` marks one that holds something its button can take back;
no shared script sets the latter.
Input and select are drawn lighter than the page, so that what can be changed stands
out from what only shows figures; the content of a section is slightly darker
than the page. The elements only look the part: reading them and reacting to
them is up to a script of the plugin. That includes the value of a slider: it
is not shown until a script writes it next to the slider.

Fields below each other, each with its name and a remark:

```html
<div class="pp-fields">
  <label for="fees">Fees</label>
  <input type="text" class="pp-input pp-number" id="fees">
  <span class="pp-field-hint">Of the whole trade.</span>
  <!-- the next field: again a label, the field and a span, which can be empty -->
</div>
```

The three parts of a field are three columns, and all fields have one width.

A field for a text that can be long, for example a remark:

```html
<pp-long-text heading="Remark">
  <textarea class="pp-input" rows="1"></textarea>
</pp-long-text>
```

The field shows the first words. The button behind it opens a window with a large
field for the same text, which can have several lines. In the field itself Enter
adds no line.

| Attribute | Meaning |
|---|---|
| `heading` | heading of the window |
| `label` | optional; replaces the English text `Expand` that the button shows while the pointer is on it |
| `close-label` | optional; replaces the English text `Close` of the button that closes the window |

A script of the plugin reads and writes the `<textarea>` only: what is typed into the
window is in it at once, and it fires `input` and `change` for that as well. Like
every field it keeps nothing by itself. The window is moved to the end of the page,
like the one of a [dialog](#dialog).

A page whose figures follow what is entered can use `pp-fields.js`. Its
`window.ppFields(...)` returns an object with all of this; the comments in the
file say how each is used:

| Function | Does |
|---|---|
| `format`, `plain`, `amount`, `percent`, `parse` | write and read figures with the separators of Portfolio Performance |
| `figure`, `text`, `day`, `choice` | make a field start with what was entered the last time, and keep what is entered as the state of the plugin |
| `setting` | the same for a field with a default, and with a button that brings it back |
| `entered`, `keep` | what is entered, for a script that changes it itself. It is kept under a name (`key`) or for the file that is open (`file`) |
| `show`, `cells`, `rows` | write figures into cells of the page, and lines into a table |
| `chart` | hands new figures to a chart |

The plugins `box_spread`, `leverage_key_figures`, `nw_in_fiat_and_assets`,
`private_property`, `rental_property`, `saving_sensitivity` and `taxes_germany` use it, and `progression`,
`sankey_over_time` and `transaction_statistics` write their figures with it.

### Time filter

A box with the two ends of a period, each a day and a time:

```html
<pp-period from="2018-01-02" to="2024-07-15"></pp-period>
```

`from` and `to` are the days it starts with, all of both included; without them
the fields are empty. The button **Maximize time range** goes back to them, so
they should be the longest period there is.

It shows nothing by itself: a script of the plugin listens for `input`, which is
sent whenever something is entered and after a click on the button, and reads
what is entered now:

```js
const filter = document.querySelector('pp-period');
filter.addEventListener('input', function () {
    const period = filter.period;
    // { from: '2018-01-02T00:00', to: '2024-07-15T23:59', isBackwards: false }
});
```

- Both minutes belong to the period. They are texts whose order is the order of
  time, so they can be compared with the `dateTime` of a transaction, cut to its
  first 16 characters.
- An end without a day is an empty text and no limit. Without a time, or with one
  that cannot be read, all of the day is included.
- `isBackwards` says that the period ends before it begins. The fields are red
  then, and so is a time that cannot be read.
- `filter.show('2020-01-01', '2020-12-31')` puts other days into the fields, all of
  both included. No `input` is sent for it.

The plugins `fuzzy_search`, `progression` and `transaction_statistics` use it.

### Timeline

Entries on a time axis, one row per group.

- Zoom with the mouse wheel or the buttons, drag to move. At first all
  entries are shown, with some room on both sides. That is also as far as
  zooming out goes.
- Entries are shown as circles with a number: how many entries are at that
  place. Zooming in splits a circle up, down to circles with a 1. The circles
  of a row never overlap. Names are never shown on the axis.
- Hovering over a circle lists its entries, at most twelve.
- A click on a circle shows the details of its entry below the timeline. If
  the circle stands for several entries, the click lists them all, and one can
  be picked from the list. **Zoom to these entries** above the list, or a
  double click on the circle, zooms in to them. Lists have the latest entry on
  top.
- A click anywhere else in the page takes the details away again, except on a
  button and in the details themselves.

```html
<pp-timeline>
  <script type="application/json">
  {
    "locale": "en",
    "groups": [ { "id": "purchase", "label": "Purchases", "color": "green" } ],
    "items": [ {
      "id": "1",
      "group": "purchase",
      "start": "2019-01-07T00:00:00",
      "label": "Example AG",
      "when": "2019-01-07",
      "title": "Buy · Example AG",
      "details": [ [ "Shares", "24" ], [ "Reference", "ppta-3f9a2c71", "copy" ] ]
    } ],
    "labels": { "hint": "Click an entry to see its details." }
  }
  </script>
</pp-timeline>
```

| Field | Meaning |
|---|---|
| `locale` | language of the axis; English if the language is not available |
| `groups[].color` | color of the row and its entries: a name of the [palette](#colors), or `#rrggbb` |
| `items[].id` | a name for the entry in the data; the element does not use it |
| `items[].start` | date and time, ISO format |
| `items[].label` | name of the entry, in the list while hovering and in the list after a click |
| `items[].when` | the date as text, shown in the list behind a number |
| `items[].title`, `items[].details` | heading and lines of the details: a name and a text; with `"copy"` as a third entry, the text is a button that copies it |
| `labels` | optional; replaces the English texts, see `DEFAULT_LABELS` in `pp-timeline.js` |

All texts are plain text. Inside the JSON, write `<` as `\u003c` so that the
data cannot end the `<script>` element. A script that makes the element
writes the data into a `<template type="application/json">` instead, because
a page in PP cannot make a `<script>`; `ppRender.timeline` and
`ppRender.chart` do so.

The timeline is built on [vis-timeline](https://visjs.github.io/vis-timeline/docs/timeline/).
All entries are in the page at once, but the library is handed only the
circles of the time that is shown, never more than some hundred. The number
of entries therefore matters little: it has been tried with up to 10000
entries, which appear about as fast as some hundred.

### Chart

A line, bar, pie or doughnut chart.

- Hovering shows the values: of all series at that place for lines and bars,
  of the slice for a pie or doughnut.
- Dragging with the left mouse button zooms in to a part of a line or bar
  chart: from where the button is pressed to where it is released, in either
  direction and however high in the chart. Dragging with the middle mouse button
  moves this part to the left or the right, and a right click shows all again.
  The axes of values follow what is shown, and a remark below the chart says that
  it is only a part.
- **Opacity of the details**, a slider below the chart, fades what hovering
  shows, so that it does not cover the chart. At 0 % it is not visible. Each chart
  has its own, and it is back at 100 % when the page is opened again.
- Bars take 60 % of the room of their category, and more of it if they would be
  narrower than 8 pixels otherwise: 240 months are still seen in a narrow page.
- **Show as table** replaces the drawing by a table of the figures that are drawn:
  after zooming in, of this part only.
- The colors are chosen by the element: those of the [palette](#colors) without
  `gray`, in their order. There are eight. A pie or doughnut with more
  slices sums up the rest as "Other"; of more than eight series only the first
  eight are drawn, and a note says so.
- The chart is drawn when it becomes visible, so it can be inside a tab or a
  section that is closed at first. The same holds for the timeline.

```html
<pp-chart>
  <script type="application/json">
  {
    "type": "bar",
    "title": "Costs per year",
    "categories": [ "2023", "2024" ],
    "series": [
      { "label": "Fees", "values": [ 12.5, 14 ] },
      { "label": "Taxes", "values": [ 30, null ] }
    ],
    "xLabel": "Year",
    "yLabel": "Costs",
    "unit": "EUR",
    "decimals": 2,
    "format": { "decimalSeparator": ",", "groupingSeparator": "." },
    "stacked": true
  }
  </script>
</pp-chart>
```

| Field | Meaning |
|---|---|
| `type` | `line`, `bar`, `pie` or `doughnut` |
| `title` | optional; heading above the chart |
| `categories` | the texts along the axis, or the names of the slices. They are shown as they are: a date must already be written the way it is to be read. |
| `series[].label` | name of the line or of the group of bars |
| `series[].values` | one number per category, `null` where there is none. A pie or doughnut shows the first series only. |
| `series[].axis` | optional; `right` for a line whose values are read off the axis on the right side |
| `series[].color` | optional; a name of the palette or `#rrggbb` instead of the element's own color |
| `xLabel` | what the categories are, written along their axis, with the unit in brackets: `Time (years)`. Also the heading of the first column of the table. Lines and bars only. |
| `yLabel` | what the values are, written along their axis. The `unit` follows in brackets: `Costs (EUR)`. Lines and bars only. |
| `unit` | optional; shown behind the values, for example `EUR` |
| `decimals` | decimals of the values in the tooltip and the table; 2 if not given |
| `format` | optional; how numbers are written. English if not given. |
| `stacked` | bars on top of each other instead of side by side; bars only |
| `filled` | a wash of color below each line; lines only |
| `height` | optional; height of the drawing in pixels |
| `marks` | optional; points an arrow with a text points at, see [Marks](#marks). Lines only. |
| `lines` | optional; straight lines between two places, see [Distances](#distances). Lines only. |
| `rightAxis` | optional; an axis on the right side with `label`, `unit` and `decimals` of its own, see [Axes](#axes). Lines only. |
| `startAtZero` | optional; `true` for axes of values that start at zero, see [Axes](#axes). Bars always do. |
| `range` | optional; the part that is shown at first, `{ "from": 3, "to": 9 }`: the first and the last category of it, counted from 0. Lines and bars only. |
| `labels` | optional; replaces the English texts, see `DEFAULT_LABELS` in `pp-chart.js` |

A script of the page can have a chart draw other figures, for example after
something was entered: `element.update(data)`, with what the JSON block
holds. The view chosen with the button, drawing or table, stays, and so do the
opacity of the details and the lines that were hidden with the legend. The part
that was zoomed in to stays if the `categories` are the same and there is no
`range`, otherwise all is shown. The plugin `box_spread` does this.

A script is told when another part of the chart is shown because of the mouse:

```js
element.addEventListener('pp-range-shown', function (event) {
    // event.detail: { range: { from: 3, to: 9 }, isMoving: false }
});
```

`range` is counted like the field of this name, and `null` stands for all of the
chart. While the part is moved, the event comes again and again with `isMoving:
true`, and once more at the end. `element.update(data)` must wait for that one:
it would end the movement. The plugin `progression` enters the period into its
time filter this way.

#### Marks

A mark is a point of a line that means something, such as the point where a
limit is reached. It is drawn as a dot, with an arrow and a text:

```json
"marks": [ { "series": 0, "at": 1.5, "text": "Sold here" } ]
```

| Field | Meaning |
|---|---|
| `marks[].series` | the line, counted from 0 |
| `marks[].at` | the category, counted from 0. 1.5 is halfway between the second and the third one: a mark can stand between two values. |
| `marks[].text` | a few words; they are written in one line |

The element puts the text where it covers no line and no other mark, as far
as there is room. A mark is left out where its line has no value, and while
its line is hidden with the legend. The table does not show the marks.

#### Distances

A straight line between two places shows how long something took, or how far
down it went. The plugin `progression` marks the largest drawdown with it:

```json
"lines": [
  { "from": { "at": 4, "value": 1200 }, "to": { "at": 7, "value": 1200 }, "dashed": true },
  { "from": { "at": 7, "value": 1200 }, "to": { "at": 7, "value": 900 }, "arrow": "end", "text": "-25 %" }
]
```

| Field | Meaning |
|---|---|
| `lines[].from`, `lines[].to` | the two places: `at` is the category, counted like that of a mark, and `value` the height |
| `lines[].text` | optional; a few words in one line |
| `lines[].arrow` | optional; `end` for the head of an arrow at `to`, `both` for one at each end |
| `lines[].dashed` | optional; `true` for a line of dashes, fainter than the others |
| `lines[].series` | optional; the line of the chart whose axis the values belong to, counted from 0. The first one if not given. Both are hidden together. |

The element puts the text next to the line. If it would cover something there, it
stands further away, with an arrow that points at the middle of the line. A
line that is hardly longer than the head of an arrow has none.

#### Axes

Every axis of a line or bar chart gets a label that says what it shows and
in which unit. For the values the element adds the unit itself; for the
categories, which are text, the unit is part of `xLabel`.

Two measures of different size belong into two charts, or one of them gets the
axis on the right side of a line chart:

```json
"series": [
  { "label": "Value (left axis)", "values": [ 10000, 10350 ] },
  { "label": "Shares (right axis)", "values": [ 52.1, 53 ], "axis": "right" }
],
"unit": "EUR",
"rightAxis": { "label": "Shares held", "decimals": 1 }
```

The left axis ends at round figures. The right one reaches exactly from the
lowest to the highest value of its lines, with some room below and above, and
has no grid of its own. With `startAtZero`, both start exactly at zero; only an
axis with a negative value reaches further down. An axis is hidden together
with its lines. Where two lines with different axes cross means nothing, so
their names should say which axis is theirs.

The axis of the categories is not a time axis, so the categories are spaced
evenly, whatever dates they stand for.

The chart is drawn by [Chart.js](https://www.chartjs.org/docs/latest/), whose
file is in `vendor/chart.js/`, and zoomed in to by
[chartjs-plugin-zoom](https://www.chartjs.org/chartjs-plugin-zoom/) of the same
project, in `vendor/chartjs-plugin-zoom/`. Nothing is loaded from the internet.

### Sankey diagram

Columns of blocks, and bands that lead from the blocks of one column to those of
the next: how something is divided, and how that changes.

- A block is as tall as its value.
- A band has a width at each of its ends. It gets wider or narrower on its way if
  they differ, for example because what it stands for has become worth more.
- A band without a block at one of its ends comes out of nothing or goes into it:
  it fades in or out.
- Hovering over a block or a band shows its details, and brings out everything
  with the same `trace`, in all columns.
- Above each column are its name and the sum of its blocks.
- The name of a block is written where it appears first and in the last column,
  if the block is tall enough.
- **Show as table** replaces the drawing by a table of the values of the blocks.
- With `lanes` each group has a lane of its own across all columns, as high as the
  group is where it is highest. What it does not need of it stays empty. Without them
  the other groups move into the room that is free.
- With `lines` there is a line between each two groups. Without lanes it bends where
  a group needs the room.
- With `fewestTurns` the groups, and the blocks in them, are drawn in the order in
  which the bands go up and down least: few of them, and not far, and a wide band
  counts as much as a narrow one. The order is the same in all columns. There are too
  many orders to try them all: the search takes up to about a second, and a better one
  than it finds can exist. If none that was tried is better than the given one, that
  one stays.
- With many columns the diagram is wider than the page and scrolls. It shows the
  last columns at first.
- It is drawn when it becomes visible, like the chart.

```html
<pp-sankey>
  <script type="application/json">
  {
    "title": "Where the shares are",
    "columns": [ "2023", "2024" ],
    "blocks": [
      { "id": "a", "column": 0, "group": "Depot A", "label": "Example AG", "value": 1000,
        "color": "blue", "trace": "example", "details": [ [ "Shares", "10" ] ] },
      { "id": "b", "column": 1, "group": "Depot A", "label": "Example AG", "value": 1500,
        "color": "blue", "trace": "example" }
    ],
    "bands": [
      { "from": "a", "to": "b", "start": 1000, "end": 1200, "label": "Example AG",
        "color": "blue", "trace": "example" },
      { "to": "b", "end": 300, "label": "Example AG, bought", "color": "blue", "trace": "example" }
    ],
    "legend": [ { "label": "Example AG", "color": "blue" } ],
    "unit": "EUR",
    "decimals": 2,
    "format": { "decimalSeparator": ",", "groupingSeparator": "." }
  }
  </script>
</pp-sankey>
```

| Field | Meaning |
|---|---|
| `title` | optional; heading above the diagram |
| `columns` | their names, from the left to the right |
| `blocks[].id` | a text that no other block has |
| `blocks[].column` | the column it is in, counted from 0 |
| `blocks[].label` | its name |
| `blocks[].value` | how tall it is; not below zero |
| `blocks[].group` | optional; its name is written above the blocks that have it. In a column they must follow each other. |
| `bands[].from`, `bands[].to` | the ids of the two blocks; the second one is in the next column. Without one of them the band fades in or out. |
| `bands[].start`, `bands[].end` | how wide the band is at `from` and at `to`, in the unit of the values. The bands at one side of a block should add up to its value. |
| `bands[].label` | its name, the heading of its details |
| `color` | optional, of a block, a band and an entry of the legend; a name of the palette or `#rrggbb`. Gray if not given. |
| `trace` | optional, of a block and a band; those with the same one are brought out together |
| `details` | optional, of a block and a band; label and value of each line that hovering shows. Without it, it is the value. |
| `legend` | optional; the names and the colors above the diagram |
| `unit`, `decimals`, `format` | as for a [chart](#chart) |
| `height` | optional; height of the drawing in pixels. Without it, it depends on the number of blocks. |
| `lanes` | optional; the names of the groups from the top to the bottom, each of which gets a lane. A group that is not named comes after them. |
| `lines` | optional; the names of the groups in the same way, if there are to be lines between them |
| `fewestTurns` | optional; `true` for the order with the fewest and shortest turns, instead of the given one. The table keeps the given one. |
| `labels` | optional; replaces the English texts, see `DEFAULT_LABELS` in `pp-sankey.js` |

The blocks of a column are drawn in the order in which they are given, unless
`fewestTurns` is set. A script of
the page can have another diagram drawn with `element.update(data)`, like a chart.
The plugin `sankey_over_time` does this.

How high the blocks are placed, so that the bands are as level as possible, is
found by [d3-sankey](https://github.com/d3/d3-sankey), in `vendor/d3-sankey/`; with
`lanes` by `pp-sankey-layout.js`.
`pp-sankey-layout.js` hands it the blocks and gives the bands their two widths,
`pp-sankey-order.js` finds the order with the fewest turns, and `pp-sankey.js` draws them. Nothing is loaded from the internet.
