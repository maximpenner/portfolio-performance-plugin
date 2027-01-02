# Patching and building

Details beyond the commands in the [README](../README.md#patching-and-building).

## How the overlay works

This repository is not a fork of Portfolio Performance (PP). It holds only the
new files and three small patches, which are applied on top of a stock PP
checkout before building:

- `overlay/` contains new files in the folder structure of PP. They are copied
  into the checkout.
- `patches/` contains changes to existing PP files. They are applied with
  `git apply`. The first adds the **Plugins** section to the sidebar and, when a
  file is opened, has its transactions remembered and Python started. The second
  lets the plugin code use the HTML parser that PP already ships. Both only add lines. The third
  corrects how PP draws the sidebar: an entry that is cut by the upper edge
  of the scrolled sidebar drew its label over the tabs of the files. That is
  an error of PP itself, seen on Linux, which shows more often with the
  longer sidebar. The patch replaces two lines of `Sidebar.java`.

`UPSTREAM` names the PP version the overlay was last tested against. For a
checkout at another commit, `apply.sh` prints a note and goes on: a newer PP
often works as well. If PP has changed the patched lines, `apply.sh` stops
before touching the checkout.

## What `apply.sh` does to the checkout

`apply.sh` copies the files of `overlay/` into the checkout and applies the
patches. It only changes files in the working tree: it never stages, unstages
or commits anything.

- Everything is checked first. If a patch does not fit, the checkout is left
  as it was.
- Applying twice gives the same result as applying once: the files are copied
  again, and a patch that is already applied is skipped.
- `apply.sh` never takes anything back. To remove the overlay, reset the
  checkout with git:

  ```sh
  cd portfolio
  git reset --hard    # the patched files
  git clean -fd       # the added files
  ```

  The same is needed before applying if a patch was changed or a file was
  removed from `overlay/`: `apply.sh` neither replaces an older version of a
  patch nor deletes a file it copied earlier.

## Where PP finds the plugins

The plugin scripts are not copied into PP. PP uses two folders:

- the **plugin folder**, a checkout of this repository or a copy of it. In its
  `plugins/` are `plugins.json`, the settings and the scripts of the plugins. PP
  only reads it.
- the **workspace folder**, with what PP keeps itself and plugins that are not
  part of the repository, see
  [writing-a-plugin.md](writing-a-plugin.md#the-folder-local). It is `local/` in
  the plugin folder until another one is chosen, and can be anywhere.

`apply.sh` writes the absolute path of this checkout into one generated file in
the PP checkout (`.../ui/plugins/registry/plugins-folder.txt`), which becomes
part of the build. PP uses it as the plugin folder until another one is chosen.
Both folders are [changed on the page behind **Plugins**](using-plugins-in-pp.md#the-two-folders).

- The built application can be copied to another place or computer. If the
  folder of the build does not exist there, PP starts without plugins, and the
  folder is chosen once.
- After this checkout was moved or renamed, choose its new place the same way,
  or run `apply.sh` and build again.
- The choices are kept in the settings of PP, in the home folder, and not in
  the application: every patched PP of the same user uses them, and a new build
  does too. Choosing the folder of the build again, or `local/` in the plugin
  folder, removes the choice.
- Under Git Bash on Windows, `apply.sh` writes the path the way Windows does
  (`C:\...`), because PP could not use the form of Git Bash (`/c/...`).
- If the folder or the list is missing or cannot be read, there are no plugin
  entries, and the page behind **Plugins** says what is wrong.

## The version of the repository

`VERSION` has the version of the plugin system, which is this repository as a
whole: `0.10.0` at present. A commit that changes what PP or a plugin does raises
the second number by one, `0.10.0` after `0.9.0`; one that changes only documents
or tests leaves it. It is there for people, nothing is compared with it. The
shared files, a part of the repository, have
[a version of their own](writing-a-plugin.md#the-version-of-the-shared-files),
because a plugin names the one it was written for.

## Which version PP was built with

`apply.sh` writes a second generated file next to the first one,
`commits.properties`, which becomes part of the build as well. The tab
**Build** of the page behind **Plugins** shows what is in it:

- of the PP checkout: the commit that was patched, when it was committed, and
  the address of its page, made from `repository` in `UPSTREAM`,
- of this repository: its version and the same as above, with the address of the
  remote `origin`, without a name or a password in it, and whether `overlay/` or
  `patches/` had changes that were not committed.

A later version or commit is shown after `apply.sh` and the build were run
again. If this folder is no git checkout, for example because it was downloaded
as an archive, its commit is unknown.

## Building

```sh
portfolio-performance-plugin/build.sh portfolio
```

`build.sh` runs the build of PP in the checkout, with PP's own `./mvnw`, and
keeps the build inside the checkout. The build needs a Java 25 JDK, in
`JAVA_HOME` or as `java` on the path. The application ends up in
`portfolio-product/target/products/name.abuchen.portfolio.product/`, in one
folder per operating system and architecture.

- Started directly, `./mvnw` puts Maven itself and everything it downloads,
  more than a gigabyte, into the home folder of the user (`.m2`). `build.sh`
  sends both into `.local-build/` of the PP checkout: Maven itself into
  `m2/wrapper/`, the downloads into `m2/repository/`.
- Some unit tests open the browser of the system. What it would store in the
  home folder goes into `.local-build/test-browser/`.
- `.local-build/` contains a `.gitignore` of its own, so git does not show
  the folder in the PP checkout. `git clean -fd` keeps the downloads;
  `git clean -fdx` deletes them, and the next build downloads them again.
- Without further arguments the application is built and its tests are
  skipped (`verify -DskipTests`). Arguments after the checkout go to Maven
  in their place.
- Only the build stays in the checkout. PP itself, once started, keeps its
  settings in `.PortfolioPerformance` in the home folder and writes a backup
  next to every file it opens, as every PP does.
- Tried: on Linux on x86_64. macOS and Git Bash on Windows were not tried.

### Launchers in one place

An optional step after building, so that the application does not have to be
looked for in those folders:

```sh
portfolio-performance-plugin/make-launchers.sh portfolio
```

It writes one launcher per built system into `bin/` of the PP checkout. A
double click on the launcher starts PP:

| Launcher | System | What it is |
|---|---|---|
| `PortfolioPerformance-linux-x86_64`, `-linux-aarch64` | Linux | a link to the program |
| `PortfolioPerformance-macos-x86_64.app`, `-macos-aarch64.app` | macOS | a link to the application |
| `PortfolioPerformance-windows-x86_64.cmd`, `-windows-aarch64.cmd` | Windows | a file of commands |

- The application is not copied, because it needs the folders next to it. A
  launcher starts it where the build put it.
- On Linux the launcher is a link and not a script, because file managers
  run a program on a double click, but open a script as text.
- The launchers find the application from their own place: they keep working
  when the checkout is moved, but not when they are copied elsewhere.
- Running the script again gives the same result. After a build the
  launchers are still right; the script is needed again only if `bin/` was
  deleted, for example by `git clean -fdx`.
- `bin/` contains a `.gitignore` of its own, so git does not show the folder
  in the PP checkout.
- Under Git Bash on Windows only the launchers for Windows are written:
  links cannot be made there.
- Tried: on Linux on x86_64, PP starts through its launcher. A double click
  in the file manager, macOS and Windows were not tried.

Changes to `plugins/` need no rebuild: a script is read from disk each time
its page is opened, and `plugins/plugins.json` with the settings of the
plugins each time a file is opened in PP or a checkbox on the page behind
**Plugins** is clicked. Only changes to `overlay/` or `patches/` have to be
applied and built again.

## Checking without building

```sh
python3 check.py
```

checks everything that needs no PP:

- the interface in [api/](api/README.md): the definitions name the fields the
  Java code names, and the example and the documents there fit them,
- `plugins/plugins.json`, the plugin folders and the table in the README
  agree, and every plugin in the list has its settings (`plugin.json`), as
  `docs/api/plugin.schema.json` defines them, and fits the versions of the
  input and of `plugins/shared/`,
- `VERSION` has a version, and what `plugins/shared/version.json` says about the
  shared files is true,
- the files of the graphical elements exist,
- the links between the documents lead somewhere,
- the [list of the documents](README.md) names every document and plugin,
- every Python plugin turns the example input into a page and passes its
  unit tests, alone in a folder: without the other plugins, and without
  `plugins/shared/` unless it says that it uses it. The folder is made in
  `local/` (`check-...`) and deleted again,
- the unit tests of the shared code and of the test files pass; tests that
  need a program this computer does not have are skipped, and their number is
  shown,
- the test files in `testfiles_pp/` are what their stories say.

The folder `local/` is not part of the repository and is not looked at. The
Java code in `overlay/` and the JavaScript plugins are checked only by
building PP and opening the plugins there. Files to open in PP for that, and
what must come out of them, are described in [testfiles.md](testfiles.md).

## Unit tests of the Java code

The overlay brings its own unit tests into PP's test bundle
`name.abuchen.portfolio.ui.tests`: for the list of plugins, the page
behind **Plugins** with its tabs, the settings of a plugin, the choice of the sidebar, the
files of the graphical elements, the files of a Python and of a JavaScript plugin,
the page of the latter, the transaction list, the transactions at the opening of
a file, the number and date format, that building the input
leaves the file as it is, that the input has the fields and the types of
`docs/api/input.schema.json`, running a Python script, the files it leaves, the
check of the HTML, the kept state and its window, the kept view, the handling
of links, the key for "select all", the errors of a JavaScript plugin, the end
of a page, the second graphics chip that is left asleep, and the sandbox around
a plugin. For the sandbox, pages and scripts try to get out in every way that is
known. This runs only them, in a checkout the overlay was applied to:

```sh
portfolio-performance-plugin/build.sh portfolio verify \
    '-Dtest=name.abuchen.portfolio.ui.plugins.**.*Test' \
    -DfailIfNoTests=false -Dsurefire.failIfNoSpecifiedTests=false
```

The tests that use the real browser need a screen: those of the sandbox and of
Python, and some of the pages and windows. Without a screen they are skipped.
