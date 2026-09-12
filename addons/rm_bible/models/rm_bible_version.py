import gzip
import json
import logging

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import file_path

_logger = logging.getLogger(__name__)

CORPUS_PATH = 'rm_bible/data/%s.json.gz'


class RmBibleVersion(models.Model):
    _name = 'rm.bible.version'
    _description = 'Bible Version'
    _order = 'sequence, id'

    name = fields.Char(required=True)
    code = fields.Char(
        required=True,
        help="Identifier of the version, also the name of the corpus file the "
             "text is loaded from (data/<code>.json.gz).",
    )
    lang_code = fields.Selection(
        selection='_selection_lang_code', string='Language', required=True,
        help="Website language this version is served for.",
    )
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    source = fields.Char(help="Where the text was imported from.")
    verse_ids = fields.One2many('rm.bible.verse', 'version_id', string='Verses')
    verse_count = fields.Integer(string='Verses Loaded', compute='_compute_verse_count')

    _sql_constraints = [
        ('code_uniq', 'unique(code)', "A Bible version with this code already exists."),
    ]

    @api.model
    def _selection_lang_code(self):
        langs = self.env['res.lang'].with_context(active_test=False).search([])
        return [(lang.code, lang.name) for lang in langs]

    @api.depends('verse_ids')
    def _compute_verse_count(self):
        grouped = self.env['rm.bible.verse']._read_group(
            [('version_id', 'in', self.ids)], ['version_id'], ['__count'],
        )
        counts = {version.id: count for version, count in grouped}
        for record in self:
            record.verse_count = counts.get(record.id, 0)

    @api.model
    def _for_lang(self, lang_code):
        """Return the version to read a given website language in.

        Falls back to the first version by sequence so a language whose Bible is
        not imported yet still shows Scripture rather than an empty page.
        """
        versions = self.search([])
        return versions.filtered(lambda v: v.lang_code == lang_code)[:1] or versions[:1]

    def action_load_corpus(self):
        """Replace this version's verses with the text of its corpus file.

        Rewritten with plain SQL: this inserts about 31 000 rows per version and
        going through create() makes a module install take minutes.
        """
        books = self.env['rm.bible.book'].search([])
        by_code = {book.code: book for book in books}

        for version in self:
            try:
                path = file_path(CORPUS_PATH % version.code, filter_ext=('.gz',))
            except FileNotFoundError:
                raise UserError(_(
                    "No corpus file shipped for %(name)s (expected %(path)s).",
                    name=version.name, path=CORPUS_PATH % version.code,
                ))
            with gzip.open(path, 'rt', encoding='utf-8') as corpus:
                content = json.load(corpus)

            missing = set(content) - set(by_code)
            if missing:
                raise UserError(_(
                    "The corpus of %(name)s refers to unknown books: %(codes)s.",
                    name=version.name, codes=', '.join(sorted(missing)),
                ))

            rows = [
                (version.id, by_code[book_code].id, by_code[book_code].testament,
                 int(chapter), int(number), text)
                for book_code, chapters in content.items()
                for chapter, verses in chapters.items()
                for number, text in verses.items()
            ]

            self.env.cr.execute("DELETE FROM rm_bible_verse WHERE version_id = %s", (version.id,))
            self.env.cr.execute_values(
                """
                INSERT INTO rm_bible_verse
                    (version_id, book_id, testament, chapter, number, text,
                     create_uid, create_date, write_uid, write_date)
                VALUES %s
                """,
                [row + (self.env.uid, fields.Datetime.now(), self.env.uid, fields.Datetime.now())
                 for row in rows],
                page_size=2000,
            )
            _logger.info("rm_bible: loaded %s verses for %s", len(rows), version.name)

        self.env['rm.bible.verse'].invalidate_model()
        self.invalidate_recordset(['verse_ids', 'verse_count'])
