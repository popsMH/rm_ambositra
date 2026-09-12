# rm_lang_mg — Malagasy for Odoo 18

Adds Malagasy (`mg_MG`) to Odoo 18 Community and translates native Odoo
vocabulary into Malagasy.

Odoo 18 ships 92 languages in `odoo/addons/base/data/res.lang.csv` and Malagasy
is not one of them, so this module creates the `res.lang` record itself and
activates it on install.

## Install

```bash
odoo-bin -c odoo.conf -d rm_ambositra -i rm_lang_mg --stop-after-init
```

Malagasy then appears active under **Settings → Translations → Languages**, and
setting a user's language to it translates the backend. `/mg/` serves the
Malagasy website (`url_code` is `mg`).

That single command covers everything except code terms — see below.

## The two kinds of term, and why there are two directories

This is the part worth understanding before changing anything here.

| | `i18n/mg.po` | `i18n_core/<module>.po` |
|---|---|---|
| Holds | field labels, view strings, menus, selection values, model names, actions | Python `_()` and JS `_t()` strings |
| Resolved by | the XML ID in each entry's `#:` reference line | the module directory the file sits in |
| Works from this module | **yes** | **no** |
| Needs deployment | no | yes, into `<module>/i18n_extra/` |

**Model and view terms** are imported by `TranslationImporter`, which builds the
target XML ID from the entry's own `#:` line
(`odoo/tools/translate.py`, `_load`) and is called with no module filter
(`ir_module.py`, `_load_module_terms` → `load_file(po_path, lang)`). So an entry
in this module's `i18n/mg.po` can translate a record owned by `base`, `web`,
`mail`, `website` — anything. On this instance one file translates records
across 33 modules.

**Code terms** are loaded per module by `CodeTranslations._get_code_translations`,
which calls `get_po_paths(module_name, lang)` and therefore only ever reads:

```
<module>/i18n/mg.po
<module>/i18n_extra/mg.po
<module>/i18n/mg_MG.po
<module>/i18n_extra/mg_MG.po
```

all four inside the module that owns the code. There is no cross-module path.
The web client's `New`, `Edit`, `Save`, `Discard`, the search panel, and the
entire chatter vocabulary (`Send message`, `Log note`, `Mark as Read`,
`Add Followers`) are `odoo-javascript` terms belonging to `web` and `mail`.
**No third-party module can translate them.** That is why `i18n_core/` exists
and why it has to be deployed rather than just shipped.

`i18n_extra/` is read after the module's own `i18n/`, so it wins on conflict,
and no core module ships an `mg.po` for it to collide with. Deploying adds
files; it never edits a file Odoo ships.

## Full workflow

```bash
# 1. install (creates + activates mg_MG, loads i18n/mg.po)
odoo-bin -c odoo.conf -d rm_ambositra -i rm_lang_mg --stop-after-init

# 2. translate: edit tools/glossary.py, never the .po files
$EDITOR tools/glossary.py

# 3. regenerate both outputs from the glossary + Odoo's own POT files
python3 tools/build_po.py \
    --core-path /path/to/odoo \
    --installed rm_ambositra --db-user odoo18

# 4. check what deploying the code terms would touch (writes nothing)
python3 tools/deploy_i18n_extra.py --config odoo.conf

# 5. deploy them for real
python3 tools/deploy_i18n_extra.py --config odoo.conf --apply

# 6. restart the server — code translations are cached in memory for the
#    life of the process, so a running server keeps serving the old strings

# 7. refresh the database-side terms
odoo-bin -c odoo.conf -d rm_ambositra -u all --i18n-overwrite --stop-after-init
```

Steps 4–7 are only needed for code terms. Model and view terms are live after
step 1, and after `-u rm_lang_mg` for any later glossary change.

If the UI still shows English after step 7, the web client's translation bundle
is cached — start once with `--dev=assets` or clear the `ir.attachment` asset
bundles.

## Translating

`tools/glossary.py` is the only file to edit. It is a `msgid → Malagasy` map;
`build_po.py` finds every core entry with a matching `msgid`, copies its
reference lines out of Odoo's shipped POT, and routes it to the right output.
Reference lines are never hand-written, so they cannot point at a record that
does not exist.

Two rules:

* **Only unambiguous vocabulary.** One glossary entry translates every
  occurrence of that `msgid` everywhere. `State` (status vs. province) and
  `Reference` (generic label vs. accounting field) are deliberately absent —
  translate those per module instead.
* **Exact strings only.** `Search...` and `Search…` are different `msgid`s and
  only the exact one matches. `build_po.py` lists unmatched glossary terms at
  the end of its run; that list is how you catch a guessed string.

Terminology already used by `rm_radio`, `rm_bible`, `rm_testimonies` and
`rm_website` is reused verbatim (New = Vaovao, Cancel = Aoka ihany,
Settings = Fandrindrana, Group By = Sokajiana araka) so the backend and the
public site speak the same Malagasy.

Month and weekday names need no translation — babel already ships Malagasy
locale data for `mg_MG` (`Janoary`, `Alatsinainy`, `12 Septambra 2026`), which
is where Odoo gets them.

## Tests

```bash
ODOO_PATH=/path/to/odoo python3 -m unittest discover -s tests -t . -v
```

They cover the traps that make a PO file silently do nothing:

* every entry carries a `#. module:` comment — `PoFileReader.__iter__`
  regex-matches it with no `None` check and raises `AttributeError` without one,
  taking down the whole file
* `i18n_core/*.po` keep their `odoo-python` / `odoo-javascript` comments —
  those comments *are* the filter `CodeTranslations` uses; an entry without one
  is invisible at runtime
* no `.pot` sits beside a `.po` — `PoFileReader` merges a sibling
  `<module>.pot`, and `polib.merge` marks entries missing from it obsolete,
  which the reader then skips
* `i18n/mg.po` carries no `code:` occurrences and `i18n_core/*.po` carry nothing
  else, so neither file pretends to do the other's job
* each `i18n_core/<module>.po` only contains that module's terms, since
  `deploy_i18n_extra.py` routes by filename
* every `msgstr` still matches the glossary

## Known limitations

* **Deployed `i18n_extra/` files do not survive a core upgrade.** They live in
  the Odoo tree. Re-run step 5 after replacing or updating core.
* **Installing a new module later does not retro-apply this module's terms.**
  `_update_translations` runs for the newly installed module and reads *its*
  PO files, not ours. Run `-u rm_lang_mg --i18n-overwrite` (or `-u all`) after
  installing anything new.
* **The glossary is not a full translation.** It covers the high-traffic
  vocabulary, not all ~57,800 core terms. `build_po.py` prints exactly what it
  matched.

## The durable fix

Upstreaming Malagasy to [Odoo's Weblate](https://www.transifex.com/odoo/) makes
`mg.po` ship inside every core module. At that point code terms load with no
deployment step, core upgrades stop erasing them, and `i18n_core/` plus
`deploy_i18n_extra.py` can both be deleted. Everything in `tools/glossary.py`
is reusable as the seed for that effort.

Until then: **do not remove the `i18n_extra` step.** It looks redundant next to
`i18n/mg.po` and is not — the per-module scoping of code translations is a hard
constraint in `odoo/tools/translate.py`, not a configuration choice.
