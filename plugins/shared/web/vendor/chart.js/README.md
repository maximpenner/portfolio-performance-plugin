# Chart.js

Third-party library, unchanged. Used by the `<pp-chart>` element.

| | |
|---|---|
| Version | 4.6.4 |
| Project | https://www.chartjs.org, https://github.com/chartjs/Chart.js |
| Package | https://registry.npmjs.org/chart.js/-/chart.js-4.6.4.tgz |
| Package checksum | `sha512-gY/VvLgTTN1lLn3CPDjkaNp3SGj8rYbE0mQy3DAGJO4Gi8wyRz3045j8srUntjZpJCwErHBJ/bww1X9OGnZdAQ==` |
| License | MIT, see `LICENSE.md` |

Files taken from the package:

| File here | Path in the package |
|---|---|
| `chart.umd.min.js` | `dist/chart.umd.min.js` |
| `LICENSE.md` | same name |

The file contains the one library Chart.js depends on (`@kurkle/color` 0.6.6,
MIT, named in a comment inside the file), so no further files are needed. It
loads nothing from the internet. Its last line names a source map; the map is
not part of this folder and is only asked for by the developer tools of a
browser.

To update: download the new package, compare its checksum with the one the npm
registry lists, replace the files above and update this table. Then open the
tab "Charts" of the plugin `elements_gallery_python` in Portfolio Performance,
in the light and in the dark theme.

## What `pp-chart.js` relies on

`../../pp-chart.js` uses the documented interface of version 4 only: the
global `Chart`, the chart types `line`, `bar`, `pie` and `doughnut`, the
options of scales, legend and tooltip, and inline plugins (`afterDatasetsDraw`,
`afterEvent`, `beforeTooltipDraw`) for the vertical line under the pointer, the
marks and lines, the pointer itself and the opacity of the details. Zooming is
done by the plugin in `../chartjs-plugin-zoom/`. A time axis
would need a date adapter, which is not part of this folder; `<pp-chart>`
therefore takes its categories as finished texts.
