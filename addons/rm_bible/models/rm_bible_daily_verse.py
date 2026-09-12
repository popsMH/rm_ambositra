import random

import pytz

from odoo import api, fields, models, tools
from odoo.osv import expression

TZ_PARAM = 'rm_bible.daily_verse_tz'
DEFAULT_TZ = 'Indian/Antananarivo'


class RmBibleDailyVerse(models.Model):
    _name = 'rm.bible.daily.verse'
    _description = 'Verse of the Day'
    _order = 'sequence, id'
    _rec_name = 'reference'

    # A reference rather than a link to rm.bible.verse: a verse record belongs to
    # one version, and the same reference has to resolve to the King James, the
    # Louis Segond or the Malagasy 1865 depending on the language of the page.
    book_id = fields.Many2one(
        'rm.bible.book', string='Book', required=True, ondelete='cascade', index=True,
    )
    chapter = fields.Integer(required=True, default=1)
    number = fields.Integer(string='Verse', required=True, default=1)
    date = fields.Date(
        string='Pinned On',
        help="Show this verse on that date instead of the rotation. Leave empty "
             "to let it take its turn in the daily rotation.",
    )
    recurrence = fields.Selection(
        [('once', 'That date only'), ('yearly', 'Every year')],
        default='once', required=True,
        help="Whether the pinned date is a one-off or comes back every year, as "
             "Christmas does.",
    )
    active = fields.Boolean(default=True)
    sequence = fields.Integer(default=10)
    reference = fields.Char(compute='_compute_reference')
    text_preview = fields.Text(
        string='Text', compute='_compute_text_preview',
        help="The verse as it reads in the language you are working in. Empty "
             "means the version of that language has no text for this reference.",
    )

    _sql_constraints = [
        ('reference_uniq', 'unique(book_id, chapter, number)',
         "This verse is already in the rotation."),
        ('chapter_positive', 'CHECK(chapter > 0)', "The chapter number must be positive."),
        ('number_positive', 'CHECK(number > 0)', "The verse number must be positive."),
    ]

    @api.depends('book_id.name', 'chapter', 'number')
    def _compute_reference(self):
        for record in self:
            record.reference = '%s %s:%s' % (
                record.book_id.name or '', record.chapter, record.number,
            )

    @api.depends('book_id', 'chapter', 'number')
    def _compute_text_preview(self):
        # One query for the whole list rather than one per row: the backend list
        # shows the pool eighty records at a time.
        self.text_preview = False
        version = self.env['rm.bible.version']._for_lang(self.env.lang)
        wanted = self.filtered('book_id')
        if not version or not wanted:
            return
        verses = self.env['rm.bible.verse'].search(expression.AND([
            [('version_id', '=', version.id)],
            expression.OR([
                [('book_id', '=', record.book_id.id),
                 ('chapter', '=', record.chapter),
                 ('number', '=', record.number)]
                for record in wanted
            ]),
        ]))
        texts = {(v.book_id.id, v.chapter, v.number): v.text for v in verses}
        for record in wanted:
            record.text_preview = texts.get(
                (record.book_id.id, record.chapter, record.number), False
            )

    #--------------------------------------------------------------------------
    # Selection
    #--------------------------------------------------------------------------

    @api.model
    def _today(self):
        """Return the current date in the timezone the church lives in.

        Left to the server the date would come out of UTC, and the verse would
        turn over at three in the morning local time.
        """
        name = self.env['ir.config_parameter'].sudo().get_param(TZ_PARAM) or DEFAULT_TZ
        try:
            timezone = pytz.timezone(name)
        except pytz.UnknownTimeZoneError:
            timezone = pytz.timezone(DEFAULT_TZ)
        return fields.Datetime.now().replace(tzinfo=pytz.utc).astimezone(timezone).date()

    @api.model
    def _for_date(self, day):
        """Return the verse of the day for ``day``, pinned records winning.

        A date pinned to that exact day beats one that only recurs on its month
        and day, so a one-off can still override Christmas.
        """
        pinned = self.search([('date', '!=', False)])
        exact = pinned.filtered(lambda r: r.recurrence == 'once' and r.date == day)
        if exact:
            return exact[0]
        yearly = pinned.filtered(
            lambda r: r.recurrence == 'yearly'
            and (r.date.month, r.date.day) == (day.month, day.day)
        )
        if yearly:
            return yearly[0]
        return self._rotation(day)

    @api.model
    def _rotation(self, day):
        """Pick from the unpinned pool, the same way for every visitor of a day.

        Shuffling on the year and indexing on the day of the year gives an order
        that reads as arbitrary while never repeating a verse until the pool has
        been through a full cycle. Pinned verses are reserved for their date and
        stay out of it.
        """
        pool = self.search([('date', '=', False)], order='id')
        if not pool:
            return self.browse()
        order = list(range(len(pool)))
        random.Random(day.year).shuffle(order)
        return pool[order[day.timetuple().tm_yday % len(pool)]]

    def _verse(self, lang_code):
        """Return the rm.bible.verse holding this reference in ``lang_code``."""
        self.ensure_one()
        version = self.env['rm.bible.version']._for_lang(lang_code)
        if not version or not self.book_id:
            return self.env['rm.bible.verse']
        return self.env['rm.bible.verse'].search([
            ('version_id', '=', version.id),
            ('book_id', '=', self.book_id.id),
            ('chapter', '=', self.chapter),
            ('number', '=', self.number),
        ], limit=1)

    @api.model
    @tools.ormcache('day', 'lang_code')
    def _today_payload(self, day, lang_code):
        """Text and reference of the verse of ``day``, as the routes serve it.

        Cached: the home page is the most requested page of the site and this
        answer only changes once a day. The language is forced onto the
        environment rather than only picking the version, so that the book name
        in the reference is translated too and the two arguments really do
        determine the result the cache is keyed on.
        """
        this = self.with_context(lang=lang_code)
        daily = this._for_date(day)
        verse = daily._verse(lang_code) if daily else None
        if not verse:
            return {}
        return {'text': verse.text, 'reference': verse.reference}

    #--------------------------------------------------------------------------
    # CRUD
    #--------------------------------------------------------------------------

    def _clear_payload_cache(self):
        self.env.registry.clear_cache()

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        self._clear_payload_cache()
        return records

    def write(self, vals):
        result = super().write(vals)
        self._clear_payload_cache()
        return result

    def unlink(self):
        result = super().unlink()
        self._clear_payload_cache()
        return result
