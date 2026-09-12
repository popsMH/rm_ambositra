# Code-term translations — not loaded from here

The files in this directory are **not read by Odoo while they sit here.**

`i18n/mg.po` (one level up) works from inside this module because model and view
terms are resolved by the XML ID in each entry's `#:` reference line, so an
entry can target a record belonging to any module.

Code terms cannot work that way. `_()` in Python and `_t()` in JavaScript are
resolved per module at runtime:

    CodeTranslations._get_code_translations(module_name, lang)
      -> get_po_paths(module_name, lang)
        -> <module>/i18n/mg.po, <module>/i18n_extra/mg.po,
           <module>/i18n/mg_MG.po, <module>/i18n_extra/mg_MG.po

Only those four paths are consulted, all inside the module the code lives in.
A third-party module has no way in. The web client's `New`, `Edit`, `Discard`
and the whole chatter vocabulary are `odoo-javascript` terms owned by `web` and
`mail`, so they can only be translated from `web/` and `mail/` themselves.

So each file here is staged, then copied into its target module by:

    tools/deploy_i18n_extra.py --config /path/to/odoo.conf --apply

which writes `<addons_path>/<module>/i18n_extra/mg.po`. That directory is read
after the module's own `i18n/`, and no Odoo-shipped `mg.po` exists to conflict
with, so deploying adds a file and never edits one.

## What not to do

* **Do not edit these files by hand.** They are generated from
  `tools/glossary.py`; `build_po.py` overwrites them and a test asserts they
  still match the glossary. Change the glossary, then regenerate.
* **Do not put a `.pot` in here or next to a deployed file.** `PoFileReader`
  merges a sibling `<module>.pot` when it finds one, and `polib.merge` marks
  every entry absent from that POT obsolete — which the reader then skips.
* **Do not copy these into `<module>/i18n/`.** That directory holds
  Odoo-shipped files; `i18n_extra/` exists precisely so third-party
  translations have somewhere to live.

## This is the workaround, not the fix

Deployed files live in the core tree and will not survive replacing or
upgrading it. Redeploy after every core update. The durable fix is to get
Malagasy onto Odoo's Weblate platform so `mg.po` ships inside each module,
at which point this whole directory can be deleted.
