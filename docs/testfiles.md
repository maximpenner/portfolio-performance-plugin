# Test files for Portfolio Performance

`testfiles_pp/` contains files that can be opened in Portfolio Performance
(PP), to see whether the plugins work, and what must come out of each file.
The securities and accounts in them are invented.

## The files

| File | Content | Shows |
|---|---|---|
| `tranches_basic.xml` | One securities account, two securities, 2018 to 2024: purchases at different prices, a sale that takes one purchase and a part of the next, a security that is sold completely and bought again. | Several tranches per security; first in, first out. |
| `tranches_transfers.xml` | Three securities accounts, two securities, 2017 to 2025: a partial transfer that splits a purchase, the rest of it later, a transfer into an account with older and newer shares of its own, a transfer back, and shares that pass through an account on one day. | Transferred shares keep the day and the price of their purchase. |
| `tranches_special.xml` | Two securities accounts, three securities, 2019 to 2024: parts of a share, two purchases at the same moment, a sale without a time on the day of a purchase, deliveries in and out, a security in US dollars. | The cases that are easy to get wrong. |
| `long_history.xml` | A savings plan from 2015 to 2026 in an accumulating and a distributing fund, a change of bank in 2021 with a full and a partial transfer, three sales, dividends; 444 bookings. | Positions of more than a hundred tranches. Also the file for `taxes_germany`. |
| `loss_pots.xml` | Two banks in Germany and one abroad, two stocks and two equity funds, 2022 to 2025: sales with a gain and with a loss, a dividend and a Vorabpauschale. | Which losses lower the tax on which gains, for the tab **Loss Pots** of `taxes_germany`. The document of the plugin [explains every step](../plugins/python/taxes_germany/docs/loss-pots.md#example). |
| `sales.xml` | Two banks in Germany and two abroad, three stocks and two equity funds, 2023 to 2026: 22 sales, a gain before a loss and a loss before a gain, losses that are carried over, fees, a stock in US dollars, sales around the end of a year. Seven payments and refunds: tax that comes back, two instalments, an advance payment, a tax return with other taxes in it. | The tax on sales. In the tab **Loss Pots** of `taxes_germany`: losses stay at their bank, in Germany and abroad. In the tab **Taxable Events**: what is [owed and paid](../plugins/python/taxes_germany/docs/tax-payments.md#sales-and-income) for each sale. |
| `impossible.xml` | More shares are sold and transferred than the securities account holds. | The checks of a plugin fail, and the page says so. `sanity_check` lists both transactions. |

Except for `impossible.xml`, every position consists of several tranches. No file
has a source of prices, so PP does not look for prices online. Nothing is
dated in the future, because PP counts the shares of today.

## Checking a plugin by eye

Open a test file in PP (**File > Open**) and open the plugin. PP writes a copy
named `<name>.backup-after-open.xml` next to a file it opens; git ignores it.
What must come out is printed by:

```sh
python3 testfiles_pp/verify.py --show                 # every file
python3 testfiles_pp/verify.py --show tranches_basic  # one file
```

It lists, for each securities account and security, the tranches that must
be left, in the order in which they are sold, as the tab **Tranches** of the
plugin `taxes_germany` does. The price is the one without the fees of the purchase:
the page shows it in the window behind **Details**.

For `loss_pots.xml` and `sales.xml` it also lists what has to be entered in the plugin, and
what the tab **Loss Pots** must show then; for `sales.xml` the tab **Taxable Events** too.

## Checking a plugin with the script

1. Allow the plugin **Save Input** to save: set `save_to_file` to `true` in
   `plugins/python/save_input/plugin.json`. It is `false` by default.
2. Open a test file in PP, and the plugin **Save Input** there. It writes what
   PP hands to a plugin into `local/save_input/output/input.json`, in place of
   what was saved there before.
3. Run:

```sh
python3 testfiles_pp/verify.py
```

4. Set `save_to_file` to `false` again.

The script finds out by the name of the file which test file the input
belongs to. It checks:

| Check | Passes if |
|---|---|
| bookings read by Portfolio Performance | the bookings PP hands to a plugin are those of the test file: every one, and no other |
| tranches | the plugin `taxes_germany` calculates the tranches that must be left: day, shares and price |
| checks of the plugin | the checks of `taxes_germany` fail where they must (only in `impossible.xml`), and its shares equal those PP counts |
| loss pots (only for `loss_pots.xml` and `sales.xml`) | with everything entered that the story names, `taxes_germany` calculates the losses of every bank and year: the new ones, what was used, what is left, and what is taxed after them. Needs `node` or `gjs`; "not run" says that this check was skipped |
| tax on the sales (only for `sales.xml`) | with the payments and the exemption order entered that the story names, it calculates for every sale the tax that is owed, what was paid, what is still open and the status. It is skipped like the one above |
| pages of the plugins | `taxes_germany` and `sanity_check` turn the input into a page that says whether something is wrong |

Inputs saved elsewhere are given as arguments:
`python3 testfiles_pp/verify.py one.json another.json`.

## How the files are made

Each file is told once, as a story in `testfiles_pp/scenarios/`: the
securities, the accounts, each booking, and the tranches that must be left; for
`loss_pots.xml` and `sales.xml` also what is entered in the plugin, and the losses of
each year; for `sales.xml` the tax on each sale too.
All of this is written down by hand from the story and not taken from a plugin.

```sh
python3 testfiles_pp/make_testfiles.py
```

writes for each story the file for PP and `expected/<name>.json`, which
`verify.py` reads. Running it again writes the same files, character for
character. `python3 check.py` fails if a file differs from its story.

| In `testfiles_pp/` | Content |
|---|---|
| `scenarios/` | The stories, one module for each test file. |
| `writer/story.py` | What a story consists of, and the words to tell it: `buy`, `sell`, `transfer`, `expect`, for the losses `enter_losses`, `expect_losses`, and for the tax on sales `pay_tax`, `enter_payment`, `enter_order`, `expect_taxes`. |
| `writer/pp_xml.py` | Writes a story as a file of PP: XML with id attributes. |
| `writer/settings.xml` | What PP puts into every new file: links to websites and the attributes it knows. Also the columns of the view PP shows first, so that PP does not count a file as changed after opening it. |
| `writer/expectation.py` | Writes what must come out of a story. |
| `tests/` | Checks the stories against themselves: the expected tranches add up to the shares booked. `loss_pots.xml` is compared with the same example in the tests of `taxes_germany`. |

To change a file or add one: change or add the story, list a new one in
`scenarios/__init__.py`, and run `make_testfiles.py`. A new file is also named in
`.gitignore`: Git ignores every other XML file, so that a file with the data of a
person is not added by accident.

## What was tried

- PP reads each file and, saved again as XML with id attributes, writes it
  back character for character. This was tried with PP's own code for reading
  and writing files, version 0.91.1.
- Each file was opened in PP, **Save Input** was run, and `verify.py` passed for
  each.
- After opening a file and after opening plugins, PP does not count the file
  as changed and closes it without asking.

## What is not covered

- Of `taxes_germany` only the tranches, the loss pots and the tax on sales are checked. There
  are no expected figures for the Vorabpauschale and its payments. Only in `loss_pots.xml`
  and `sales.xml` would a wrong one be noticed: it would change the losses.
- What is entered for these two files is handed to the calculation of the page by the
  script. Whether the fields of the page do the same is seen only by eye.
- For `sanity_check` the script checks that its page says that nothing was
  found, and for `impossible.xml` that it does not say so. Which transactions
  it lists there is not checked.
- The page inside PP is not read back. `verify.py` runs the same script with
  the same input and checks that page.
- Opening the files in PP and running **Save Input** is done by hand; there
  is no script for it.
- PP keeps the columns of every view in the file. A view of PP other than
  the first one, for example **All Securities**, makes PP count the file as
  changed; answer "No" when PP asks to save.
- The files are in the format of PP 0.91 (version 70 of the file format). An
  older PP cannot read them.
