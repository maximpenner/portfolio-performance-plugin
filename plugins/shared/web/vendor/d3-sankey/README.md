# d3-sankey

Third-party library, unchanged. Finds the places of the blocks of a Sankey
diagram; used by the `<pp-sankey>` element.

| | |
|---|---|
| Version | 0.12.3 |
| Project | https://github.com/d3/d3-sankey |
| Package | https://registry.npmjs.org/d3-sankey/-/d3-sankey-0.12.3.tgz |
| Package checksum | `sha512-nQhsBRmM19Ax5xEIPLMY9ZmJ/cDvd1BG3UVvt5h3WRxKg5zGRbvnteTyWAbzeSvlh3tW7ZEmq4VwR5mB3tutmQ==` |
| License | BSD-3-Clause, see `LICENSE` |

Files taken from the package:

| File here | Path in the package |
|---|---|
| `d3-sankey.min.js` | `dist/d3-sankey.min.js` |
| `LICENSE` | same name |

It needs `d3-array` 1 or 2, see `../d3-array/`, which must be loaded before it.
Its function `sankeyLinkHorizontal` also needs `d3-shape`, which is not part of
this folder: `<pp-sankey>` draws its bands itself. The library loads nothing
from the internet.

To update: download the new package, compare its checksum with the one the npm
registry lists, replace the files above and update this table. Then open the
tab "Sankey diagram" of the plugin `elements_gallery_python` in Portfolio
Performance, in the light and in the dark theme.

## What `pp-sankey-layout.js` relies on

`../../pp-sankey-layout.js` uses the documented interface only: `d3.sankey()`
with `nodeAlign`, `nodeSort`, `nodeWidth`, `nodePadding` and `extent`, the field
`fixedValue` of a node, and of the result the places `y0` and `y1` of each node.
