# vis-timeline

Third-party library, unchanged. Used by the `<pp-timeline>` element.

| | |
|---|---|
| Version | 8.8.0 |
| Project | https://github.com/visjs/vis-timeline |
| Package | https://registry.npmjs.org/vis-timeline/-/vis-timeline-8.8.0.tgz |
| Package checksum | `sha512-pPYPYeW7C/+/EgpJT+tH7F9sHs4WXbsN804nCAAhKlpGlTgi2U1tPImrjqmK41DjZLpimoeCzRtRCgU+2qC05A==` |
| License | Apache-2.0 or MIT, see `LICENSE.md` |

Files taken from the package:

| File here | Path in the package |
|---|---|
| `vis-timeline-graph2d.min.js` | `standalone/umd/vis-timeline-graph2d.min.js` |
| `vis-timeline-graph2d.min.css` | `styles/vis-timeline-graph2d.min.css` |
| `LICENSE.md`, `LICENSE.Apache-2.0.txt`, `LICENSE.MIT.txt` | same names |

The "standalone" build contains the libraries vis-timeline depends on, so no
further files are needed.

To update: download the new package, compare its checksum with the one the npm
registry lists, replace the files above and update this table. Then check the
two points below.

## What `pp-timeline.js` relies on

`../../pp-timeline.js` uses the library beyond its documented interface in two
places. Both were written for version 8.8.0 and can break with an update.

| In `pp-timeline.js` | Relies on | To check after an update |
|---|---|---|
| `entriesOf()` | `timeline.itemSet.getItemById()` and the `data.uiItems` of a circle that stands for several entries; neither is documented | hovering over a circle with a number above 1 lists its entries |
| `finishFirstDrawing()` | the first drawing shows the single entries together with the circles that stand for them, and the next drawing is right | a page with a timeline shows the final numbers at once, not after a second |
