#!/usr/bin/env python3
"""Generate the module's PO files from glossary.py and Odoo's own POT files.

Reference lines are load-bearing: an entry is applied to the record named by its
``#:`` line, so those lines are never hand-written here. They are copied out of
the POT files Odoo ships (``<module>/i18n/<module>.pot``), which guarantees
every reference points at a record that actually exists.

Two outputs, because Odoo resolves the two kinds of term differently:

``i18n/mg.po``
    Entries whose occurrences are ``model:`` / ``model_terms:``. Import resolves
    these by the XML ID inside the occurrence line, so one file in this module
    can translate records belonging to base, web, mail, website, ... A single
    entry carries the merged occurrences of every module that uses that msgid.

``i18n_core/<module>.po``
    Entries whose occurrences are ``code:`` (Python ``_()`` / JS ``_t()``).
    Those are read per module from the module's own directory and cannot be
    loaded from here, so they are split per target module and deployed by
    deploy_i18n_extra.py.

Usage:
    ./build_po.py --core-path /path/to/odoo
    ./build_po.py --core-path /path/to/odoo --only web,mail,base
"""

import argparse
import os
import sys
from collections import defaultdict
from pathlib import Path

try:
    import polib
except ImportError:
    sys.exit("polib is required: pip install polib")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glossary import GLOSSARY  # noqa: E402

LANG = 'mg'
MODULE_ROOT = Path(__file__).resolve().parent.parent

# Written into every generated header. deploy_i18n_extra.py refuses to overwrite
# a file that does not carry it, so a hand-maintained i18n_extra/mg.po is safe.
MARKER = 'X-Generated-By: rm_lang_mg/tools/build_po.py'

PY_COMMENT = 'odoo-python'
JS_COMMENT = 'odoo-javascript'


def header(source_note):
    """Return PO metadata. ``Plural-Forms`` is singular: Malagasy does not inflect for number."""
    return {
        'Project-Id-Version': 'Odoo Server 18.0',
        'Report-Msgid-Bugs-To': '',
        'Last-Translator': 'rm_lang_mg',
        'Language-Team': 'Malagasy',
        'Language': LANG,
        'MIME-Version': '1.0',
        'Content-Type': 'text/plain; charset=UTF-8',
        'Content-Transfer-Encoding': '8bit',
        'Plural-Forms': 'nplurals=1; plural=0;',
        'X-Generated-By': 'rm_lang_mg/tools/build_po.py',
        'X-Generated-From': source_note,
    }


def installed_modules(args):
    """Return the set of installed module names from an Odoo database."""
    try:
        import psycopg2
    except ImportError:
        sys.exit("--installed needs psycopg2 (it ships with Odoo's own requirements)")
    conn = psycopg2.connect(dbname=args.installed, host=args.db_host, port=args.db_port,
                            user=args.db_user, password=args.db_password)
    try:
        with conn.cursor() as cr:
            cr.execute("SELECT name FROM ir_module_module WHERE state = 'installed'")
            return {row[0] for row in cr.fetchall()}
    finally:
        conn.close()


def find_pots(core_path):
    """Yield (module_name, pot_path) for every POT Odoo ships under core_path."""
    for pot in sorted(Path(core_path).rglob('i18n/*.pot')):
        yield pot.stem, pot


def classify(entry):
    """Split an entry's occurrences into (code, model) lists, dropping deprecated ones."""
    code, model = [], []
    for occ, line in entry.occurrences:
        if occ.startswith('code:'):
            code.append((occ, line))
        elif occ.startswith(('model:', 'model_terms:')):
            model.append((occ, line))
        # selection: and sql_constraint: occurrences are skipped by Odoo's reader
    return code, model


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--core-path', required=True,
                    help="Root of the odoo source tree to read POT files from")
    ap.add_argument('--only', default='',
                    help="Comma-separated module list; limits which POTs are read")
    ap.add_argument('--installed', metavar='DB',
                    help="Read the module list from DB instead of --only. Translations "
                         "for modules that are not installed would never resolve to a "
                         "record, so scoping to the database keeps the output honest.")
    ap.add_argument('--db-host', default=os.environ.get('PGHOST', 'localhost'))
    ap.add_argument('--db-port', default=os.environ.get('PGPORT', '5432'))
    ap.add_argument('--db-user', default=os.environ.get('PGUSER'))
    ap.add_argument('--db-password', default=os.environ.get('PGPASSWORD'))
    ap.add_argument('--quiet', action='store_true', help="Only print the summary")
    args = ap.parse_args()

    only = {m.strip() for m in args.only.split(',') if m.strip()}
    if args.installed:
        only |= installed_modules(args)

    # msgid -> merged model occurrences, and the modules they came from
    model_occ = defaultdict(list)
    model_mods = defaultdict(set)
    # module -> msgid -> (occurrences, comment_kinds)
    code_by_mod = defaultdict(dict)

    pots = 0
    for module, pot_path in find_pots(args.core_path):
        if only and module not in only:
            continue
        try:
            pot = polib.pofile(str(pot_path))
        except Exception as exc:
            print(f"  ! skipped {pot_path}: {exc}", file=sys.stderr)
            continue
        pots += 1
        for entry in pot:
            if entry.msgid not in GLOSSARY:
                continue
            code, model = classify(entry)
            if model:
                for occ in model:
                    if occ not in model_occ[entry.msgid]:
                        model_occ[entry.msgid].append(occ)
                model_mods[entry.msgid].add(module)
            if code:
                kinds = set()
                comment = entry.comment or ''
                if PY_COMMENT in comment:
                    kinds.add(PY_COMMENT)
                if JS_COMMENT in comment:
                    kinds.add(JS_COMMENT)
                if not kinds:
                    # No marker means the code filter would drop it anyway.
                    continue
                slot = code_by_mod[module].setdefault(entry.msgid, ([], set()))
                for occ in code:
                    if occ not in slot[0]:
                        slot[0].append(occ)
                slot[1].update(kinds)

    # ---------------- i18n/mg.po : model and view terms ----------------
    po = polib.POFile(wrapwidth=78)
    po.metadata = header('Odoo 18.0 POT files (model and view terms)')
    for msgid in sorted(model_occ):
        mods = sorted(model_mods[msgid])
        po.append(polib.POEntry(
            msgid=msgid,
            msgstr=GLOSSARY[msgid],
            # A "#. module:" comment is mandatory: PoFileReader regex-matches it
            # without a None check and raises AttributeError when it is absent.
            # For model occurrences the effective module is read from the
            # occurrence line itself, so this one only has to be present.
            comment='module: %s' % mods[0],
            occurrences=model_occ[msgid],
        ))
    out = MODULE_ROOT / 'i18n' / f'{LANG}.po'
    out.parent.mkdir(parents=True, exist_ok=True)
    po.save(str(out))

    # ---------------- i18n_core/<module>.po : code terms ----------------
    core_dir = MODULE_ROOT / 'i18n_core'
    core_dir.mkdir(parents=True, exist_ok=True)
    # Prune first: a narrower --only/--installed run than the previous one would
    # otherwise leave files behind for modules no longer in scope, and
    # deploy_i18n_extra.py would happily push them into the addons path.
    pruned = 0
    for stale in core_dir.glob('*.po'):
        if stale.stem not in code_by_mod:
            stale.unlink()
            pruned += 1
    written = {}
    for module in sorted(code_by_mod):
        cpo = polib.POFile(wrapwidth=78)
        cpo.metadata = header(f'Odoo 18.0 {module}.pot (code terms)')
        for msgid in sorted(code_by_mod[module]):
            occs, kinds = code_by_mod[module][msgid]
            # The odoo-python / odoo-javascript comments are the filter
            # CodeTranslations uses to pick code terms up. Dropping them makes
            # the entry invisible to the runtime.
            comment = '\n'.join(['module: %s' % module] + sorted(kinds))
            cpo.append(polib.POEntry(
                msgid=msgid, msgstr=GLOSSARY[msgid],
                comment=comment, occurrences=occs,
            ))
        cpo.save(str(core_dir / f'{module}.po'))
        written[module] = len(cpo)

    # ---------------- summary ----------------
    if not args.quiet:
        print(f"read {pots} POT files\n")
        print(f"i18n/{LANG}.po            {len(po):>5} model/view entries"
              f"  (loads on install, no core writes)")
        print(f"i18n_core/               {sum(written.values()):>5} code entries"
              f" across {len(written)} modules  (needs deploy_i18n_extra.py)")
        if pruned:
            print(f"{'':25} {pruned:>5} stale file(s) removed (out of scope now)")
        for module, n in sorted(written.items(), key=lambda kv: -kv[1]):
            print(f"    {module:<28} {n:>4}")
        missed = sorted(set(GLOSSARY) - set(model_occ) - {
            m for mod in code_by_mod.values() for m in mod})
        print(f"\nglossary terms: {len(GLOSSARY)}"
              f"   matched: {len(GLOSSARY) - len(missed)}   unused: {len(missed)}")
        if missed:
            print("unused here -- either the owning module is not in scope, or the\n"
                  "msgid is not spelled exactly as core spells it. Check the second\n"
                  "case before assuming the first:")
            for m in missed:
                print(f"    {m!r}")


if __name__ == '__main__':
    main()
