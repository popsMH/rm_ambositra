from odoo import api, fields, models


class RmBibleVerse(models.Model):
    _name = 'rm.bible.verse'
    _description = 'Bible Verse'
    _order = 'version_id, book_id, chapter, number'
    _rec_name = 'reference'

    version_id = fields.Many2one(
        'rm.bible.version', string='Version', required=True, ondelete='cascade', index=True,
    )
    book_id = fields.Many2one(
        'rm.bible.book', string='Book', required=True, ondelete='cascade', index=True,
    )
    chapter = fields.Integer(required=True, default=1)
    number = fields.Integer(string='Verse', required=True, default=1)
    # Not translatable: each version carries its own wording and its own
    # versification, so a verse of the KJV is a different record from the verse
    # of the Louis Segond that happens to share its reference.
    text = fields.Text(required=True)
    testament = fields.Selection(related='book_id.testament', store=True)
    reference = fields.Char(compute='_compute_reference')

    _sql_constraints = [
        ('verse_uniq', 'unique(version_id, book_id, chapter, number)',
         "This verse already exists for that version, book and chapter."),
        ('chapter_positive', 'CHECK(chapter > 0)', "The chapter number must be positive."),
        ('number_positive', 'CHECK(number > 0)', "The verse number must be positive."),
    ]

    # There is deliberately no check that chapter <= book.chapter_count: how many
    # chapters a book has is a property of the version, not of the book. The
    # Malagasy 1865 follows the Hebrew division and runs Joel to 4 chapters where
    # the English canon stops at 3.

    @api.depends('book_id.name', 'chapter', 'number')
    def _compute_reference(self):
        for record in self:
            record.reference = '%s %s:%s' % (
                record.book_id.name or '', record.chapter, record.number,
            )
