# chartjs-plugin-zoom

Third-party library, unchanged. The plugin of the Chart.js project for zooming;
used by the `<pp-chart>` element.

| | |
|---|---|
| Version | 3.1.0 |
| Project | https://www.chartjs.org/chartjs-plugin-zoom/, https://github.com/chartjs/chartjs-plugin-zoom |
| Package | https://registry.npmjs.org/chartjs-plugin-zoom/-/chartjs-plugin-zoom-3.1.0.tgz |
| Package checksum | `sha512-McDzg/4OZUcyFG1XfsZ3xmXGavtwIz8lQp5YSEXr57O3JAR5mdDsyZ0XvEwF/Pw6p1h7Qs3n2kF1lnMXFRhuJQ==` |
| License | MIT, see `LICENSE.md` |

Files taken from the package:

| File here | Path in the package |
|---|---|
| `chartjs-plugin-zoom.min.js` | `dist/chartjs-plugin-zoom.min.js` |
| `LICENSE.md` | same name |

It needs Chart.js 3.2 or later, see `../chart.js/`, and nothing else. It loads
nothing from the internet. Its last line names a source map; the map is not
part of this folder and is only asked for by the developer tools of a browser.

To update: download the new package, compare its checksum with the one the npm
registry lists, replace the files above and update this table. Then zoom in to
and move the line and bar charts in the tab "Charts" of the plugin
`elements_gallery_python` in Portfolio Performance.

## What `pp-chart.js` relies on

The script registers itself with Chart.js. `../../pp-chart.js` uses its
documented interface only: the options `zoom.drag`, `zoom.mode`, `zoom.onZoom`,
`zoom.onZoomComplete`, `pan` and `limits`, and the functions `zoomScale` and
`resetZoom` of a chart.
