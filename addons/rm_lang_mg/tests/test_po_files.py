"""Checks on the generated PO files.

Runnable without a database or a running server::

    python -m unittest discover -s addons/rm_lang_mg/tests -v

The tests that need Odoo's own reader are skipped when odoo is not importable.
Point ODOO_PATH at the source tree to include them::

    ODOO_PATH=/path/to/odoo python -m unittest discover -s addons/rm_lang_mg/tests -v
"""

import os
import sys
import textwrap
import unittest
from pathlib import Path

import polib

MODULE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(MODULE_ROOT / 'tools'))

import build_po  # noqa: E402
from glossary import GLOSSARY  # noqa: E402

# A fixture holding one of each kind of entry, plus the awkward combination of
# an entry that is both a code term and a model term.
FIXTURE = textwrap.dedent('''\
    msgid ""
    msgstr ""
    "Language: mg\\n"
    "Content-Type: text/plain; charset=UTF-8\\n"
    "Plural-Forms: nplurals=1; plural=0;\\n"

    #. module: web
    #. odoo-javascript
    #: code:addons/web/static/src/views/view_button/view_button.js:0
    msgid "New"
    msgstr "Vaovao"

    #. module: base
    #: model:ir.model.fields,field_description:base.field_res_partner__name
    msgid "Name"
    msgstr "Anarana"

    #. module: website
    #: model_terms:ir.ui.view,arch_db:website.layout
    msgid "Home"
    msgstr "Fandraisana"

    #. module: mail
    #. odoo-python
    #. odoo-javascript
    #: code:addons/mail/models/mail_thread.py:0
    #: code:addons/mail/static/src/core/common/thread.js:0
    #: model:ir.model.fields,field_description:mail.field_mail_message__subject
    msgid "Subject"
    msgstr "Lohahevitra"
    ''')


def load_odoo_reader():
    """Import Odoo's PoFileReader, or return None when odoo is not on the path."""
    odoo_path = os.environ.get('ODOO_PATH')
    if odoo_path and odoo_path not in sys.path:
        sys.path.insert(0, odoo_path)
    try:
        from odoo.tools.translate import PoFileReader
        return PoFileReader
    except Exception:
        return None


class TestClassify(unittest.TestCase):
    """build_po.classify must split occurrences the same way Odoo's reader does."""

    def setUp(self):
        self.entries = {e.msgid: e for e in polib.pofile(FIXTURE)}

    def test_code_only_entry(self):
        code, model = build_po.classify(self.entries['New'])
        self.assertEqual(len(code), 1)
        self.assertEqual(model, [])

    def test_model_entry(self):
        code, model = build_po.classify(self.entries['Name'])
        self.assertEqual(code, [])
        self.assertEqual(len(model), 1)

    def test_model_terms_entry(self):
        code, model = build_po.classify(self.entries['Home'])
        self.assertEqual(code, [])
        self.assertEqual(len(model), 1)

    def test_entry_that_is_both(self):
        """An entry with code and model occurrences belongs in both outputs."""
        code, model = build_po.classify(self.entries['Subject'])
        self.assertEqual(len(code), 2)
        self.assertEqual(len(model), 1)

    def test_nothing_is_dropped(self):
        """Every occurrence of every fixture entry is accounted for."""
        for entry in self.entries.values():
            code, model = build_po.classify(entry)
            self.assertEqual(len(code) + len(model), len(entry.occurrences),
                             f"lost an occurrence of {entry.msgid!r}")


class TestFixtureRoundTrip(unittest.TestCase):
    """The fixture must survive a write/read cycle through Odoo's own reader."""

    def test_odoo_reader_agrees_with_classify(self):
        PoFileReader = load_odoo_reader()
        if PoFileReader is None:
            self.skipTest("odoo not importable; set ODOO_PATH")
        rows = list(PoFileReader(FIXTURE))
        by_type = {}
        for row in rows:
            by_type.setdefault(row['type'], []).append(row)
        # 'New' -> 1 code; 'Subject' -> 1 code (the reader keeps only the first
        # code occurrence per entry, for its uniqueness constraint) + 1 model
        self.assertEqual(len(by_type['code']), 2)
        self.assertEqual(len(by_type['model']), 2)
        self.assertEqual(len(by_type['model_terms']), 1)
        # The module of a model row comes from the occurrence, not the comment.
        names = {(r['module'], r['src']) for r in by_type['model']}
        self.assertIn(('base', 'Name'), names)
        self.assertIn(('mail', 'Subject'), names)


class TestGeneratedFiles(unittest.TestCase):
    """Invariants the generated files must hold or Odoo silently drops them."""

    @classmethod
    def setUpClass(cls):
        cls.model_po = MODULE_ROOT / 'i18n' / 'mg.po'
        cls.core_dir = MODULE_ROOT / 'i18n_core'
        if not cls.model_po.exists():
            raise unittest.SkipTest("run tools/build_po.py first")

    def all_files(self):
        return [self.model_po] + sorted(self.core_dir.glob('*.po'))

    def test_every_entry_has_a_module_comment(self):
        """PoFileReader regex-matches "#. module:" with no None check.

        An entry without it raises AttributeError and takes the whole file down.
        """
        for path in self.all_files():
            for entry in polib.pofile(str(path)):
                self.assertRegex(entry.comment or '', r'module[s]?: \w+',
                                 f"{path.name}: {entry.msgid!r} has no module comment")

    def test_no_entry_is_untranslated(self):
        for path in self.all_files():
            for entry in polib.pofile(str(path)):
                self.assertTrue(entry.msgstr.strip(),
                                f"{path.name}: {entry.msgid!r} has an empty msgstr")

    def test_headers(self):
        for path in self.all_files():
            meta = polib.pofile(str(path)).metadata
            self.assertEqual(meta.get('Language'), 'mg', path.name)
            # Malagasy does not inflect for number.
            self.assertEqual(meta.get('Plural-Forms'), 'nplurals=1; plural=0;', path.name)
            self.assertIn('charset=UTF-8', meta.get('Content-Type', ''), path.name)
            self.assertIn('build_po.py', meta.get('X-Generated-By', ''), path.name)

    def test_no_pot_beside_the_po_files(self):
        """A sibling <module>.pot would be merged in by PoFileReader.

        polib.merge marks entries missing from the POT obsolete, and the reader
        skips obsolete entries, so a stray POT would silently void this module's
        cross-module entries.
        """
        for directory in (self.model_po.parent, self.core_dir):
            self.assertEqual(list(directory.glob('*.pot')), [],
                             f"{directory} must not contain a .pot")

    def test_model_file_has_no_code_occurrences(self):
        """Code terms are unreachable from this module, so shipping them here misleads."""
        for entry in polib.pofile(str(self.model_po)):
            for occ, _ in entry.occurrences:
                self.assertFalse(occ.startswith('code:'),
                                 f"i18n/mg.po: {entry.msgid!r} carries a code occurrence")

    def test_core_files_have_only_code_occurrences(self):
        for path in sorted(self.core_dir.glob('*.po')):
            for entry in polib.pofile(str(path)):
                for occ, _ in entry.occurrences:
                    self.assertTrue(occ.startswith('code:'),
                                    f"{path.name}: {entry.msgid!r} has a non-code occurrence")

    def test_core_files_keep_their_runtime_filter_comment(self):
        """CodeTranslations only picks up entries carrying these exact comments."""
        for path in sorted(self.core_dir.glob('*.po')):
            for entry in polib.pofile(str(path)):
                comment = entry.comment or ''
                self.assertTrue('odoo-python' in comment or 'odoo-javascript' in comment,
                                f"{path.name}: {entry.msgid!r} would be filtered out")

    def test_core_file_module_matches_its_filename(self):
        """deploy_i18n_extra.py routes by filename; a mismatch deploys to the wrong module."""
        for path in sorted(self.core_dir.glob('*.po')):
            for entry in polib.pofile(str(path)):
                self.assertIn(f'module: {path.stem}', entry.comment or '',
                              f"{path.name}: {entry.msgid!r} belongs to another module")

    def test_translations_come_from_the_glossary(self):
        for path in self.all_files():
            for entry in polib.pofile(str(path)):
                self.assertEqual(entry.msgstr, GLOSSARY.get(entry.msgid),
                                 f"{path.name}: {entry.msgid!r} drifted from the glossary")


if __name__ == '__main__':
    unittest.main(verbosity=2)
