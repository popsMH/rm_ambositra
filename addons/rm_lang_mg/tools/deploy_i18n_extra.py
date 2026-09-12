#!/usr/bin/env python3
"""Deploy the code-term PO files into each target module's i18n_extra/ directory.

Why this exists
---------------
Python ``_()`` and JavaScript ``_t()`` terms are loaded per module, and only
from the module the code lives in (``CodeTranslations._get_code_translations``
calls ``get_po_paths(module_name, lang)``, which only looks inside that one
module). The web client's "New" / "Edit" / "Discard" and the whole chatter
vocabulary are ``odoo-javascript`` terms belonging to ``web`` and ``mail``, so
they cannot be translated from rm_lang_mg no matter what it ships.

``get_po_paths`` reads, in order:

    <module>/i18n/mg.po
    <module>/i18n_extra/mg.po
    <module>/i18n/mg_MG.po
    <module>/i18n_extra/mg_MG.po

so ``i18n_extra/mg.po`` is read after the module's own ``i18n/`` directory and
wins on conflict. Writing there adds a file; it never edits one Odoo ships.

Safety rules this tool holds itself to
--------------------------------------
* Writes only to ``<module>/i18n_extra/mg.po``. Never touches ``<module>/i18n/``.
* Dry-run unless ``--apply`` is passed.
* Refuses to overwrite an ``i18n_extra/mg.po`` that does not carry this tool's
  marker in its header, so a hand-maintained file is never clobbered. A few core
  modules (l10n_iq, l10n_sa, l10n_eg, account_edi_proxy_client) already ship an
  ``i18n_extra/`` directory, so the directory existing is not by itself a sign
  that this tool wrote the file.
* Never writes a ``.pot`` next to the deployed file. ``PoFileReader`` merges a
  sibling ``<module>.pot`` when one exists, and ``polib.merge`` marks entries
  absent from the POT obsolete, which the reader then skips.

Usage:
    ./deploy_i18n_extra.py --addons-path /path/to/odoo/addons,/path/to/odoo/odoo/addons
    ./deploy_i18n_extra.py --config /path/to/odoo.conf --apply
    ./deploy_i18n_extra.py --config /path/to/odoo.conf --clean --apply
"""

import argparse
import configparser
import shutil
import sys
from pathlib import Path

LANG = 'mg'
MODULE_ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = MODULE_ROOT / 'i18n_core'

# Must match the header key build_po.py writes.
MARKER = 'X-Generated-By: rm_lang_mg/tools/build_po.py'


def addons_paths(args):
    """Return the addons directories to search, from --addons-path or --config."""
    raw = []
    if args.config:
        parser = configparser.ConfigParser()
        parser.read(args.config)
        raw += parser.get('options', 'addons_path', fallback='').split(',')
    if args.addons_path:
        raw += args.addons_path.split(',')
    paths = []
    for item in raw:
        item = item.strip()
        if not item:
            continue
        path = Path(item).expanduser().resolve()
        if path.is_dir():
            paths.append(path)
        else:
            print(f"  ! not a directory, skipped: {path}", file=sys.stderr)
    if not paths:
        sys.exit("no usable addons path; pass --addons-path or --config")
    return paths


def locate(module, paths):
    """Return the directory of `module`, identified by its __manifest__.py."""
    for base in paths:
        candidate = base / module
        if (candidate / '__manifest__.py').is_file():
            return candidate
    return None


def is_ours(target):
    """True when `target` carries our marker, i.e. this tool wrote it."""
    try:
        # The marker lives in the PO header, well inside the first block.
        with target.open(encoding='utf-8', errors='replace') as fh:
            return MARKER in fh.read(4096)
    except OSError:
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--addons-path', default='',
                    help="Comma-separated addons directories to resolve modules in")
    ap.add_argument('--config', help="odoo.conf to read addons_path from")
    ap.add_argument('--apply', action='store_true',
                    help="Actually write. Without it the run is a dry run.")
    ap.add_argument('--symlink', action='store_true',
                    help="Symlink instead of copy, so edits to i18n_core/ take "
                         "effect without redeploying (development only)")
    ap.add_argument('--clean', action='store_true',
                    help="Remove previously deployed files instead of writing them")
    ap.add_argument('--verbose', '-v', action='store_true')
    args = ap.parse_args()

    if not SOURCE_DIR.is_dir():
        sys.exit(f"{SOURCE_DIR} does not exist; run build_po.py first")

    paths = addons_paths(args)
    if args.verbose:
        print("addons paths:")
        for path in paths:
            print(f"    {path}")
        print()

    sources = sorted(SOURCE_DIR.glob('*.po'))
    if not sources:
        sys.exit(f"no .po files in {SOURCE_DIR}; run build_po.py first")

    planned, skipped, missing = [], [], []
    for source in sources:
        module = source.stem
        moddir = locate(module, paths)
        if not moddir:
            missing.append(module)
            continue
        target = moddir / 'i18n_extra' / f'{LANG}.po'
        if target.exists() and not is_ours(target):
            skipped.append((module, target))
            continue
        planned.append((module, source, target))

    verb = 'remove' if args.clean else ('symlink' if args.symlink else 'copy')
    print(f"{'APPLY' if args.apply else 'DRY RUN'} — would {verb} "
          f"{len(planned)} file(s)\n")
    for module, source, target in planned:
        if args.clean and not target.exists():
            if args.verbose:
                print(f"    -  {module:<24} nothing deployed")
            continue
        print(f"    {'-' if args.clean else '+'}  {module:<24} {target}")

    if missing:
        print(f"\nnot found in the addons path ({len(missing)}), skipped:")
        print("    " + ", ".join(missing))
    if skipped:
        print(f"\nREFUSED ({len(skipped)}): an i18n_extra/{LANG}.po exists that this "
              f"tool did not write. Merge it by hand or move it aside.")
        for module, target in skipped:
            print(f"    !  {module:<24} {target}")

    if not args.apply:
        print("\nNothing was written. Re-run with --apply to make these changes.")
        return 1 if skipped else 0

    done = 0
    for module, source, target in planned:
        if args.clean:
            if target.exists() or target.is_symlink():
                target.unlink()
                done += 1
                # Leave the directory if anything else lives in it.
                try:
                    target.parent.rmdir()
                except OSError:
                    pass
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() or target.is_symlink():
            target.unlink()
        if args.symlink:
            target.symlink_to(source.resolve())
        else:
            shutil.copyfile(source, target)
        done += 1

    print(f"\n{verb}: {done} file(s).")
    if not args.clean:
        print("""
Next steps — neither is optional:

  1. Restart the Odoo server. Code translations are cached in memory by
     CodeTranslations for the life of the process, so a running server will
     keep serving the old strings.

  2. Refresh the database-side terms:
       odoo-bin -c <conf> -d <db> -u all --i18n-overwrite --stop-after-init

  3. JavaScript terms are served in the web client's translation bundle. If the
     UI still shows English, regenerate assets (start once with
     --dev=assets, or delete the ir.attachment asset bundles).""")
    return 1 if skipped else 0


if __name__ == '__main__':
    sys.exit(main())
