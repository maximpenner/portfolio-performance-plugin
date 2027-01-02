# Repository Guidelines

This repository adds a plugin system to Portfolio Performance (PP) as an
overlay. `README.md` gives the overview and the folder structure, `docs/` has
everything else: `docs/README.md` lists the documents, and `docs/api/`
describes the interface between PP and a plugin.

## Rules

1. **`README.md` is changed only with the owner's approval.** Propose the
   change and wait for a yes. If something in the README has become wrong, say
   so instead of fixing it.
2. **PP is changed only through this repository.** New files go into
   `overlay/`, changes to existing PP files become a patch in `patches/`.
   Never edit the PP checkout by hand: run `apply.sh`, then rebuild PP.
3. **Keep everything local.** Create no files outside this repository and the
   PP checkout, and download nothing, without asking first.
4. **One folder per plugin**, inside the folder of its language. The entry
   script has the name of the folder, no other plugin has this name, the
   settings are in `plugin.json` of the folder, and the plugin is listed in
   `plugins/plugins.json`. `plugins/` holds files of the repository only: what
   belongs to one copy of it alone, such as the states and the plugins that
   are not part of the repository, is in `local/`, which Git ignores.
5. **A plugin can be self-contained**, and none depends on more than it says:
   - What every plugin needs comes from PP itself, never from
     `plugins/shared/`: the input, the colors and the font, keeping the state,
     showing errors.
   - A plugin uses `plugins/shared/` only if it says so in its `plugin.json`
     (`uses_shared`).
   - A plugin never uses a file of another plugin.
   - A JavaScript plugin may have several files, all in its folder.
6. **Parsing, calculating and rendering stay apart**, in code and in folders.
   See `docs/writing-a-plugin.md`.
7. **Shared code has one place.** Code for several plugins of one language
   goes into `plugins/shared/<language>/`, in the folders `parse/`,
   `calculate/` and `render/`. Graphical elements go into
   `plugins/shared/web/`, and their files are listed in `assets.json` there.
   A change of what plugins may use there raises the version in
   `plugins/shared/version.json`; see `docs/writing-a-plugin.md`.
8. **Documentation other than the README is in `docs/`**, and what concerns a
   single plugin in `docs/` of its folder. What PP hands to a plugin and gets
   back from it is described only in `docs/api/`, with its definitions and an
   example: other documents link to it. Update a document in the same change
   that alters the behavior it describes.
9. **Commit and push only when asked.** A commit that changes what PP or a plugin
   does raises the version in `VERSION`, see `docs/patching-and-building.md`.

## No personal information

The repository holds no personal information. A check for it covers the
entire repository, not only the files that changed, and whatever is found is
removed.

- **What counts:** names of people, email and postal addresses, phone
  numbers, names of users and computers, paths of a home folder, passwords
  and keys, numbers of accounts, depots and taxes, and real holdings,
  transactions, balances or documents of a bank.
- **Where to look:** every file that Git would commit, with its name. Also
  what a text search does not find: what a picture shows, the metadata of
  pictures and other binary files, the content of archives, and the test
  files and examples, whose data must be made up.
- **The commit itself:** its message, and the name and the email address that
  Git writes into it. The owner decides which ones are used.
- **What was committed before** stays in the history when it is removed from
  the files. If something is found there, stop and tell the owner; the
  history is not rewritten without approval.
- **In doubt, ask.** Whether something is meant to be public, such as the
  address of this repository or the authors named in third-party files, is
  decided by the owner.

Report what was checked, what was found and what was removed. A report never
repeats a password or a key, it names only the place.

## Java code in `overlay/`

These files become part of PP and follow the `AGENTS.md` of the PP
repository: its formatter, its rules for comments and for externalized
strings. Texts are English only for now.

## Checks

A change is checked as far as it reaches. A change in `docs/`, `plugins/` or
`testfiles_pp/` needs the part "Without PP" and the points below that it
touches. A change in `overlay/`, `patches/` or one of the shell
scripts also needs the parts "With PP" and "PP stays as it is". A check of
the entire repository goes through every point of this section.

Report what was run and what was only read, and name what was left out.
Something that was only read is not checked.

### Without PP

```sh
python3 check.py
```

It must pass on every point. It checks that the definitions, the example and
the documents in `docs/api/` fit each other and the names in the Java code,
that `plugins/plugins.json`, the plugin folders and the table in the README name
the same plugins in the same groups, that every plugin has its settings and
fits the versions of the input and of the shared files, that `VERSION` has a
version, that `version.json` says about the shared files what is true, that the
files of the graphical elements exist, that the links between the documents lead somewhere,
that `docs/README.md` lists every document and plugin, that every Python plugin
turns the example input into a page, that the Python unit tests pass, and that
the test files in `testfiles_pp/` are what their stories say. Each Python plugin and its tests
run alone in a folder, without the other plugins and, unless it says that it
uses them, without the shared files (rule 5). The tests of what `taxes_germany`,
`nw_in_fiat_and_assets`, `progression`, `box_spread`, `leverage_key_figures`,
`private_property`, `rental_property`, `saving_sensitivity`, `sankey_over_time` and `transaction_statistics`
calculate in their pages, of how a figure is written, of what `box_spread`,
`private_property`, `rental_property` and `saving_sensitivity` write into their cells, of what the time
filter reads, of the part of a chart that is shown after zooming in and of its
bars, and of the places and the order in a Sankey diagram, need `node` or `gjs`; "not run" below the unit tests
says that they were skipped.

### With PP

```sh
# apply the overlay to a checkout next to this repository, then build
./apply.sh ../portfolio
./build.sh ../portfolio

# build and run only the unit tests of the plugin system
./build.sh ../portfolio verify \
    '-Dtest=name.abuchen.portfolio.ui.plugins.**.*Test' \
    -DfailIfNoTests=false -Dsurefire.failIfNoSpecifiedTests=false
```

PP is built only with `build.sh`, never with `./mvnw` directly: that would
put Maven and its downloads into the home folder (rule 3). The build needs a
Java 25 JDK, in `JAVA_HOME` or as `java` on the path. The unit tests are in
`overlay/name.abuchen.portfolio.ui.tests/`, in the same packages as the
classes they test. A change in `plugins/` needs no rebuild. JavaScript
plugins have no tests and run only inside PP.

- **Applying.** The checkout is at the commit of `UPSTREAM` and has no other
  changes. `apply.sh` runs twice; the second run applies no patch and leaves
  the same files.
- **Building.** The build succeeds, with its Checkstyle, and the unit tests
  pass.
- **Launchers.** `make-launchers.sh` writes a launcher for every built
  system, and PP starts through the one of this computer.
- **The section in PP.** "Plugins" is in the sidebar, with the groups of
  `plugins.json` below it and the plugins below their group. A group shows its
  name and its description. The page of "Plugins" has three tabs that look
  like those of a plugin:
  - **Build** names the version of PP and the one in `VERSION`, each with its
    commit as `git log` shows it, and below the latter, moved in as parts of
    it, the version of the input (`apiVersion`) and the one of
    `plugins/shared/`.
  - **Add/Remove** lists every group and plugin of `plugins.json` with
    language, state and a checkbox. A click on a checkbox takes the plugin out
    of the sidebar or puts it back at once, and changes `local/sidebar.json`
    and nothing else. The page stays where it was scrolled to.
  - **Workspace** shows the folders and files in `local/` as a tree, also a
    file that was just added in a file manager. A folder that was closed stays
    closed. Of a folder of `check.py` it shows only the name, as test content.
- **The two folders.** With a build whose folder does not exist, PP starts, the
  sidebar has no plugins, and the page of **Plugins** names the missing file.
  **Change plugin folder...** refuses a folder without a list; with a right one
  the plugins are there at once, in every open file, and after a restart.
  **Change workspace folder...** refuses a folder that holds the plugins; after
  it, entries are read from and written to the new folder alone. Changing one
  folder leaves the other, if it exists.
- **Local plugins.** A plugin in `local/plugins/` with its entry in the list
  there is shown, also one that uses `plugins/shared/`, and `git status`
  shows neither it nor its state. Its folder can be replaced without losing
  its state. A second plugin of the same name, and one for a version of
  `plugins/shared/` that does not fit, are left out and named on the page of
  **Plugins**.
- **Every plugin.** Each one opens and shows its page, in the light and in
  the dark theme. `failing_plugin_script` and `failing_plugin_html` show
  the page for an error. Opening a plugin does not mark the file of PP as
  changed.
- **Python ahead.** Some seconds after a file was opened, also the first
  Python plugin shows its page within about half a second. Plugins that are
  opened one after the other without a pause show their page as well. With no
  Python plugin in the sidebar, no browser is started when a file is opened.
- **After a pause.** A plugin that is opened after a minute without use shows
  its page as fast as one that is opened right after another, also on a laptop
  with a second graphics chip of NVIDIA.
- **The sandbox.** `forbidden_access_python` and `forbidden_access_javascript`
  say that every attempt was blocked. A click on a link shows its address and
  asks; after a "No", nothing happens on a further click. A Python script and
  a page that never end are stopped, and no process of them is left, also not
  after PP was closed. `save_input` saves nothing by default. With
  `save_to_file` set to `true` in its `plugin.json` it saves its file, and the
  status names the folder.
- **Change Log.** After a transaction was added, one deleted and one
  changed, the plugin lists all three, also after the file was saved. After
  closing and opening the file it lists nothing.
- **Self-contained.** A JavaScript plugin with `"uses_shared": false` gets
  nothing from `plugins/shared/`, and one with several files runs with all of
  them. An error names the file and the line.
- **State.** What is entered in a stateful plugin is there again after
  opening the page again. **Reset state** deletes it and runs the plugin
  again: the fields show what they started with, also when the state was
  first entered in the page that is open. **Show state** shows the content of
  the file, also of what was entered a moment ago. A stateless plugin has
  neither button. With a stateful plugin open for two files, what is entered in
  both pages is kept.
- **View.** After leaving a page and coming back, the same tab is shown, the
  same sections are open and the tables are sorted as before. Another open
  file has a view of its own. **Reset state** puts the page back to how it
  is written. Nothing of this is written to a file.
- **Select all.** Ctrl+A selects the content of the field that is in use in
  the page of a plugin, otherwise the whole page. In a table of PP it still
  selects every row, also after a plugin was open.
- **Test files.** Each file of `testfiles_pp/` is opened in PP, **Save
  Input** is run, and `python3 testfiles_pp/verify.py` passes; see
  `docs/testfiles.md`.

### PP stays as it is

The plugin system only reads. It never changes the data of a file, and
without a plugin PP works as it does without the overlay, except for the
sidebar that is drawn correctly when scrolled. Every point holds
after every change in `overlay/` or `patches/`.

- **The input only reads.** The code in `input/` calls no setter and no
  method of PP that changes an object. Some getters of PP create an empty
  object where the file has none, and PP would save it: such a field is read
  with `input/StoredField.java` instead. `InputIsReadOnlyTest` saves a file
  before and after the input was built and compares both, for the sample
  file of PP, for a file whose entries have nothing but a name and for one
  whose entries have everything (`SampleFiles`). Whatever is added to the
  input is added to the last one, and all pass. `InputSchemaTest` compares the
  input of all three with `docs/api/input.schema.json`.
- **A plugin runs in a sandbox.** What comes from a plugin is shown and run
  only through `page/SandboxBrowser.java` and `runner/PythonHost.java`, whatever
  its language, and no program is started for it. `SandboxBrowserTest` and
  `ScriptRunnerTest` try every known way out, with `page/attacks.js` and
  `runner/attacks.py`; a new way is added there first. Nothing is taken out of
  the sandbox without the owner's approval.
- **A page cannot reach the file.** A page calls PP through `ppPageShown`,
  `ppSaveState`, `ppSaveView` and `ppOpenLink` and through nothing else, and
  none of them touches the data of the file. Each of them checks what it is
  given: a page can call it at any time and with any text. The page behind
  **Plugins**, which is no page of a plugin, has one function of its own,
  `ppEnablePlugin`, and so has the page that runs Python, `ppPythonReady` and
  `ppPythonAnswer`. A further function for pages needs the owner's approval.
- **PP writes only into the workspace folder**, `local/` or the one that was
  chosen. Which folders were chosen is kept in the settings of PP, by
  `registry/PluginFolder.java` and `registry/WorkspaceFolder.java`. The state
  of each stateful plugin (`<name>/state/state.json`), by
  `state/PluginState.java`, the files a Python plugin leaves
  (`<name>/output/`), by `state/PluginOutput.java`, and the choice of the
  sidebar (`sidebar.json`), by `registry/HiddenPlugins.java`. The view of a
  page and the transactions at the opening of a file stay in memory. Only
  `save_input` leaves a file, and only if the user has set `save_to_file` to
  `true` in its `plugin.json`; in the repository it is `false`.
- **The patches change little.** `patches/` changes `Navigation.java`,
  `MANIFEST.MF` and `Sidebar.java` and no other file. The first two patches
  only add lines. The third replaces two lines of `Sidebar.java`, those that
  set the clipping when an entry of the sidebar is drawn: without it, an
  entry cut by the edge of the scrolled sidebar draws its label over the
  tabs of the files. A further patch that removes or changes a line of PP
  needs the owner's approval. No file of `overlay/` has the path of a file
  of PP.
- **PP's own tests pass** with the overlay applied, the tests of the user
  interface together with those of the plugin system:

  ```sh
  ./build.sh ../portfolio verify \
      '-Dtest=name.abuchen.portfolio.ui.**.*Test' \
      -DfailIfNoTests=false -Dsurefire.failIfNoSpecifiedTests=false
  ```

- **In PP.** A file on disk is the same, byte for byte, before and after
  every plugin was opened, and PP does not mark it as changed. With
  `plugins/plugins.json` missing or broken, PP still starts and opens a
  file, and the page of **Plugins** says what is wrong. The entries of the
  sidebar above and below **Plugins** are those of PP. With the sidebar
  scrolled so that an entry is cut by its upper edge, nothing of the entry
  is drawn over the tabs of the files.

### Code

- The rules above hold, in particular 4 to 7: one folder per plugin, no
  plugin that depends on more than it says, parsing, calculating and
  rendering apart, shared code in one place. Code that exists twice in the
  plugins of this repository is moved to the shared place or named in
  `docs/limitations.md`.
- Python: the standard library only; `forbidden_access_python` also tries `js`,
  the browser around the Python in PP. No unused import, name or parameter,
  no line longer than 120 characters. In a plugin that calculates
  (`timeline`, `change_log`, `sanity_check`,
  `price_check`, `progression`, `nw_in_fiat_and_assets`, `taxes_germany`,
  `box_spread`, `leverage_key_figures`, `private_property`,
  `rental_property`, `saving_sensitivity`, `sankey_over_time`, `transaction_statistics`) the texts of the page are in
  `rendering/labels.py`; texts that several plugins write alike are in
  `plugins/shared/python/render/`.
- Java: as said under "Java code in `overlay/`". `PluginMessages.java` and
  `messages.properties` have the same keys, sorted, and every key is used.
- JavaScript: no syntax error, and nothing is loaded from the internet;
  libraries are in `plugins/shared/web/vendor/`, and Pyodide, which runs
  Python, is in `runner/pyodide/`, unchanged.
- Shell scripts: they also run with the old bash of macOS and with Git Bash
  on Windows.
- What changed has a test, and the test fails when the code is broken.
- A comment describes the code as it stands, not the change that led to it.

### Code against documents

Each of these is said in more than one place. All places must say the same,
and every one of them is read, not only the first. The Java files are in
`overlay/name.abuchen.portfolio.ui/src/name/abuchen/portfolio/ui/plugins/`,
and `parse/` is `plugins/shared/python/parse/`.

| What | Where |
|---|---|
| Groups of `plugins.json`, settings in `plugin.json`: names, defaults, limits; `local/plugins/` | `registry/PluginRegistry.java`, `registry/PluginSettings.java`, `check.py`, `docs/api/plugin.schema.json`, `docs/api/plugin.md`, `docs/writing-a-plugin.md`, `docs/using-plugins-in-pp.md` |
| Sections a plugin can ask for, keys of the input | `input/*.java`, `docs/api/input.schema.json`, `docs/api/plugin.schema.json`, `docs/api/input.example.json`, `docs/api/input.md`, `plugins/shared/python/parse/` |
| The overview of the interface; the shortest plugins, shown there as they are | `docs/api/README.md`, `hello_python`, `hello_javascript` |
| Kinds and fields of a transaction | `input/TransactionList.java`, `parse/model.py`, `parse/transactions.py`, `plugins/shared/python/render/transaction_cells.py`, `docs/api/input.schema.json`, `docs/api/input.md` |
| Version of the input: `apiVersion`, `input_version` | `input/PluginInput.java`, `registry/VersionNumber.java`, `check.py`, `docs/api/input.schema.json`, `docs/api/input.example.json`, `docs/api/input.md`, `parse/document.py`, `plugins/shared/version.json`, `plugin.json` of each plugin |
| Version of `plugins/shared/`: its form, what fits, what it stands for | `plugins/shared/version.json`, `registry/VersionNumber.java`, `check.py`, `docs/writing-a-plugin.md`, `plugin.json` of each plugin |
| What a plugin gets from `plugins/shared/`; the files of a plugin, their places and their order | `registry/PluginFiles.java`, `registry/PythonFiles.java`, `registry/SharedAssets.java`, `runner/run_plugin.py`, `runner/python-worker.js`, `page/ScriptHostPage.java`, `page/script-host.js`, `docs/api/plugin.md`, `docs/writing-a-plugin.md`, `docs/limitations.md` |
| The transactions at the opening of a file | `input/FileAtOpening.java`, `patches/0001-navigation-plugins-section.patch`, `docs/api/input.md`, `parsing/` and `docs/` of `change_log` |
| What a plugin can do and cannot do; the functions for its page | `page/SandboxPage.java`, `page/SandboxBrowser.java`, `page/sandbox-page.js`, `page/sandbox-frame.js`, `runner/PythonHost.java`, `view/PageBrowser.java`, `docs/api/README.md`, `docs/api/plugin.md`, `docs/using-plugins-in-pp.md`, `docs/limitations.md`, both plugins `forbidden_access_...`, "PP stays as it is" above |
| Files a plugin leaves: names, limits, folder | `state/PluginOutput.java`, `runner/run_plugin.py`, `runner/ScriptRunner.java`, `messages.properties`, `docs/api/plugin.md` |
| State of a plugin and choice of the sidebar: `ppState`, `ppSaveState`, `pluginState`, the files in `local/`, the limit | `state/PluginState.java`, `state/JsonChange.java`, `registry/HiddenPlugins.java`, `view/PageBrowser.java`, `parse/document.py`, `plugins/shared/web/pp-fields.js`, `docs/api/plugin.md`, `docs/api/input.md`, `docs/writing-a-plugin.md`, `docs/using-plugins-in-pp.md` |
| View of a page: `ppView`, `ppSaveView`, what is kept, the limit | `state/ViewMemory.java`, `view/PageBrowser.java`, `plugins/shared/web/pp-elements.js`, `plugins/shared/web/README.md`, `docs/api/plugin.md`, `docs/api/input.md`, `docs/using-plugins-in-pp.md`, `docs/limitations.md` |
| How a Python script is run: stdin and stdout, the version of Python, the timeout, the limit of the output | `runner/ScriptRunner.java`, `runner/PythonHost.java`, `runner/run_plugin.py`, `runner/python-host.js`, `runner/python-worker.js`, `runner/pyodide/README.md`, `docs/api/plugin.md`, `docs/using-plugins-in-pp.md`, `docs/limitations.md` |
| Colors and fonts handed to a page | `theme/PluginTheme.java`, `plugins/shared/web/pp-elements.css`, `docs/api/input.schema.json`, `docs/api/input.md`, `docs/writing-a-plugin.md` |
| Graphical elements and their attributes | `plugins/shared/web/*.js` and `*.css`, `plugins/shared/python/render/`, `plugins/shared/web/README.md`, both gallery plugins, `page/PluginOverviewPage.java` for what is in `pp-elements.js` and `pp-elements.css` |
| Versions on the page of **Plugins**: names in the generated file, where they come from; the version of the repository | `VERSION`, `apply.sh`, `check.py`, `registry/Versions.java`, `input/PluginInput.java`, `page/BuildTab.java`, `docs/patching-and-building.md`, `docs/using-plugins-in-pp.md` |
| The plugin folder and the workspace folder: the one of the build, the chosen ones | `apply.sh`, `registry/PluginFolder.java`, `registry/WorkspaceFolder.java`, `view/PluginOverviewView.java`, `docs/patching-and-building.md`, `docs/using-plugins-in-pp.md`, `docs/limitations.md` |
| The page of **Plugins** and its tabs | `view/PluginOverviewView.java`, `page/PluginOverviewPage.java`, `page/BuildTab.java`, `page/AddRemoveTab.java`, `page/WorkspaceTab.java`, `registry/LocalFolder.java`, `check.py` for the name of its folders, `docs/using-plugins-in-pp.md` |
| Texts shown by PP | `PluginMessages.java`, `messages.properties`, `docs/using-plugins-in-pp.md` |
| What `apply.sh`, `build.sh` and `make-launchers.sh` do | the scripts, the comment at their top, `docs/patching-and-building.md`, the README |
| References to transactions: form of the code, who finds them | `plugins/shared/python/calculate/references.py`, `plugins/shared/javascript/calculate/references.js`, `docs/references.md`, `docs/` of `taxes_germany`, `sanity_check`, `timeline` and `fuzzy_search` |
| What a plugin calculates | its `calculating/` folder, `plugins/shared/python/calculate/`, the document in its `docs/` folder |
| The test files and what they contain | `testfiles_pp/scenarios/`, `docs/testfiles.md`; the example of `loss_pots.xml` also in `docs/loss-pots.md` and `tests/loss_pots_example.py` of `taxes_germany` |
| Folders and files | the tree in the README, the tables of files in the documents |
| The documents and what each plugin is for | `docs/README.md`, the table of plugins in the README, `plugin.json` of each plugin |
| Version of PP and of its file format | `UPSTREAM`, `testfiles_pp/writer/pp_xml.py`, `docs/testfiles.md` |

Also:

- Every command in a document runs as it is written.
- Every example in a document, JSON or code, fits the code.
- Every number and name in a document is right: limits, counts, names of
  files, plugins, functions and buttons.

### Stale files and stale text

- After a rename or a removal, the whole repository is searched for the old
  name: files, folders, documents, comments, tests, `plugins.json` and
  `plugin.json`, texts.
- Nothing is left that nothing uses: a module that is not imported, a file
  of `plugins/shared/web/` that `assets.json` does not list, test data
  that no test reads, a text key without use, an empty folder.
- `git status` shows nothing that should be ignored (`__pycache__`, the
  saved input, the state of a plugin), and git ignores nothing that should
  be kept. Scripts that are started directly are executable.
- No data of a person is in the repository: no saved input, no state of a
  plugin, no path with the name of a user.
- `apply.sh` never deletes. After a file was removed from `overlay/` or
  renamed there, the old copy and its compiled class are still in the PP
  checkout; the check uses a checkout without them.
- `docs/limitations.md` and every "What is not covered" and "What was
  tried" in the documents are read line by line: what is no longer true is
  removed, a new limit is added. The same for the words "draft", "for now"
  and "not tried".
- The README is read like every other document. If something in it is
  wrong, say so and propose the change (rule 1).

### Staying local

- Nothing was created outside this repository and the PP checkout, and
  nothing was downloaded without asking (rule 3). After a build there is no
  `.m2` in the home folder.
- Every program started for a check is stopped again, and no other.
