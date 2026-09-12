from odoo import api, fields, models


class RmBibleBook(models.Model):
    _name = 'rm.bible.book'
    _description = 'Bible Book'
    _order = 'sequence, id'

    name = fields.Char(required=True, translate=True)
    code = fields.Char(
        required=True,
        help="Language independent identifier of the book, e.g. JHN for John. "
             "Use it when importing verses so the import does not depend on the "
             "language the book names were loaded in.",
    )
    sequence = fields.Integer(default=10)
    testament = fields.Selection(
        [('old', 'Old Testament'), ('new', 'New Testament')],
        required=True,
        default='old',
    )
    chapter_count = fields.Integer(string='Chapters', required=True, default=1)
    verse_ids = fields.One2many('rm.bible.verse', 'book_id', string='Verses')
    verse_count = fields.Integer(string='Verses Loaded', compute='_compute_verse_count')

    _sql_constraints = [
        ('code_uniq', 'unique(code)', "A Bible book with this code already exists."),
    ]

    @api.depends('verse_ids')
    def _compute_verse_count(self):
        grouped = self.env['rm.bible.verse']._read_group(
            [('book_id', 'in', self.ids)], ['book_id'], ['__count'],
        )
        counts = {book.id: count for book, count in grouped}
        for record in self:
            record.verse_count = counts.get(record.id, 0)
