# Fuse.js

Third-party library that finds text which is nearly, not exactly, what was
asked for. Used by the plugin `search_transactions`.

| | |
|---|---|
| Version | 7.5.0 |
| Project | http://fusejs.io, https://github.com/krisk/Fuse |
| Package | https://registry.npmjs.org/fuse.js/-/fuse.js-7.5.0.tgz |
| Package checksum | `sha512-sQtrEfA+ez/3G0cCZecF70oqpCRttCexYUG4mUrtWL49ULUzUyxokt5kyqwtKzj1270RaKih+hcP3qLcumccow==` |
| License | Apache-2.0, see `LICENSE` |

Files taken from the package:

| File here | Path in the package |
|---|---|
| `fuse.global.js` | `dist/fuse.min.cjs`, with four lines added |
| `LICENSE` | same name |

The library depends on no other one, and it loads nothing from the internet.

## The four added lines

The package has no file that a page can take in as it is: its files are
written for programs that load modules. A plugin page holds every script as
plain text, so `fuse.global.js` puts four lines around the file of the
package. They make the library the global `Fuse`:

```js
/* Added by portfolio-performance-plugin: the first three lines and the last line of this file. They make
   Fuse.js a global of the page; between them is dist/fuse.min.cjs of the package, unchanged. See README.md. */
(function () { var module = { exports: {} };
... dist/fuse.min.cjs ...
window.Fuse = module.exports; })();
```

Nothing else is changed: without its first three lines and its last line,
`fuse.global.js` is `dist/fuse.min.cjs` byte for byte (sha256
`544ef125b4c80b83bd6dc9ac11ed35d7b9b38a189fad261f0871db2294969164`).

To update: download the new package, compare its checksum with the one the npm
registry lists, put the four lines around its `dist/fuse.min.cjs`, replace
`LICENSE` and update the table and the checksum above. Then open the plugin
`search_transactions` in Portfolio Performance and try the points below.

## How a plugin gets it

`../../assets.json` lists the file under `fuse.js`. Portfolio Performance
puts it into the page of a JavaScript plugin whose script contains
`new Fuse(`, before the script of the plugin.

## What `search_transactions` relies on

`plugins/javascript/search_transactions/calculating/search.js` uses the
documented interface of version 7 only: `new Fuse(list, options)` with a list
of lists of text and the positions of the cells as `keys`, and
`search(text)`, whose results name the record as `refIndex` and the places
found as `matches` (`key`, and `indices` with the first and the last sign of
each place).

It sets these options, and what they do is to be tried after an update:

| Option | What the plugin expects |
|---|---|
| `useTokenSearch`, `tokenize: /\S+/gu` | what is typed is split into words at the spaces, and into nothing smaller |
| `tokenMatch: 'all'` | a record is found only if every word is in it, in any cell |
| `threshold: 0.25` | a quarter of the signs of a word may differ: one of four to seven, two of eight to eleven and so on, none in a shorter word; two swapped signs count as two |
| `ignoreDiacritics` | `e` finds `é` |
| `includeMatches` | the places found, for marking them in the table |
| `shouldSort: false` | the records come in the order of the list |

The search with the signs `=`, `'`, `!`, `^` and `$` as commands
(`useExtendedSearch`) stays switched off: what is typed is text and nothing
else.
