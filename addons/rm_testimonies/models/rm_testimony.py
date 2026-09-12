import base64
import io
import logging

from odoo import _, api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

try:
    import mutagen
except ImportError:
    mutagen = None
    _logger.warning("mutagen is not installed: audio durations will only be "
                    "filled by the browser when a file is chosen in a form.")

PAGE_URL = '/fijoroana-vavolombelona'
AUDIO_ROUTE = '%s/audio' % PAGE_URL
REVIEWER_GROUP = 'rm_testimonies.group_rm_testimony_reviewer'
REVIEW_ACTIVITY = 'mail.mail_activity_data_todo'


class RmTestimony(models.Model):
    _name = 'rm.testimony'
    _description = 'Testimony'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc, id desc'

    name = fields.Char(string='Title', required=True, translate=True, tracking=True)
    speaker = fields.Char(required=True, help="Name of the person giving the testimony, as shown on the page.")
    description = fields.Text(translate=True)
    date = fields.Date(required=True, default=fields.Date.context_today)

    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('to_review', 'To Review'),
            ('validated', 'Validated'),
            ('rejected', 'Rejected'),
        ],
        string='Status',
        required=True,
        default='draft',
        copy=False,
        tracking=True,
        help="Only validated testimonies appear on the website. What a visitor "
             "sends arrives to review, never straight on the page.",
    )
    website_url = fields.Char(compute='_compute_website_url')

    audio_url = fields.Char(
        string='Audio Link',
        help="Address of an audio file hosted elsewhere. Left aside when a file "
             "is uploaded below, which takes precedence.",
    )
    audio_file = fields.Binary(string='Audio File', attachment=True)
    audio_filename = fields.Char(string='Audio Filename')
    audio_src = fields.Char(compute='_compute_audio_src')
    # Stored so the backend can list the testimonies still waiting for their
    # recording: an attachment-backed binary field cannot be searched on.
    has_audio = fields.Boolean(string='Has Audio', compute='_compute_has_audio', store=True)
    duration = fields.Integer(
        string='Duration (seconds)',
        help="Length of the recording, shown next to the speaker's name. Read "
             "from the file when one is attached, so it rarely needs typing. "
             "Leave at zero to hide it.",
    )
    duration_display = fields.Char(string='Duration', compute='_compute_duration_display')

    source = fields.Selection(
        [('church', 'Church'), ('visitor', 'Visitor')],
        required=True,
        default='church',
        help="Church testimonies are recorded by the team. Visitor testimonies "
             "come from the form on the page and reach it only once validated.",
    )
    submitter_phone = fields.Char(
        string='Phone',
        help="Contact number left by a visitor with their submission. Never shown on the page.",
    )
    submitter_town = fields.Char(
        string='Town / Region',
        help="Where the person is writing from. Never shown on the page.",
    )

    reviewed_by = fields.Many2one(
        'res.users', string='Reviewed by', readonly=True, copy=False,
    )
    reviewed_on = fields.Datetime(string='Reviewed on', readonly=True, copy=False)
    review_note = fields.Text(
        string='Review Note',
        help="Why the testimony was rejected, or any note the team wants to keep "
             "about it. Never shown on the page.",
    )

    _sql_constraints = [
        ('duration_positive', 'CHECK(duration >= 0)', "The duration cannot be negative."),
    ]

    @api.depends('audio_file', 'audio_url', 'write_date')
    def _compute_audio_src(self):
        """Address the page's player loads, empty when there is no recording yet.

        An uploaded file is served by this module's own route rather than by
        /web/content: visitors are public users and hold no read right on the
        model, so the route is what decides that a published testimony may be
        streamed.
        """
        for record in self:
            if record.audio_file and isinstance(record.id, int):
                version = int(record.write_date.timestamp()) if record.write_date else 0
                record.audio_src = '%s/%s?v=%s' % (AUDIO_ROUTE, record.id, version)
            else:
                record.audio_src = record.audio_url or ''

    #--------------------------------------------------------------------------
    # Duration
    #--------------------------------------------------------------------------

    @api.model
    def _audio_duration(self, encoded):
        """Length in whole seconds of a base64 encoded recording, 0 if unreadable.

        The browser already measures the file it is about to send, in the back
        office form as on the website; this is what covers everything else, such
        as a record written by an import or by another module.
        """
        if not encoded or mutagen is None:
            return 0
        try:
            raw = base64.b64decode(encoded)
            parsed = mutagen.File(io.BytesIO(raw))
            # Compared against None on purpose: what File() returns behaves like
            # the tag dictionary, so an untagged recording -- a phone voice memo,
            # typically -- is falsy while still carrying a readable length.
            if parsed is None or getattr(parsed, 'info', None) is None:
                return 0
            return round(parsed.info.length)
        except Exception:
            # A file mutagen cannot parse must not stop the record being saved.
            _logger.info("Could not read the duration of an audio file.", exc_info=True)
            return 0

    def _fill_missing_duration(self, vals):
        """Add the measured duration to vals when a file arrives without one."""
        if vals.get('audio_file') and not vals.get('duration'):
            duration = self._audio_duration(vals['audio_file'])
            if duration:
                vals = dict(vals, duration=duration)
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        return super().create([self._fill_missing_duration(vals) for vals in vals_list])

    def write(self, vals):
        # A new file with no duration alongside it replaces whatever the old one
        # measured, so a stale length is never left on screen.
        if vals.get('audio_file') and not vals.get('duration'):
            vals = dict(vals, duration=self._audio_duration(vals['audio_file']))
        return super().write(vals)

    @api.depends('audio_file', 'audio_url')
    def _compute_has_audio(self):
        for record in self:
            record.has_audio = bool(record.audio_file or record.audio_url)

    @api.depends('duration')
    def _compute_duration_display(self):
        for record in self:
            if record.duration > 0:
                minutes, seconds = divmod(record.duration, 60)
                record.duration_display = '%d:%02d' % (minutes, seconds)
            else:
                record.duration_display = ''

    def _compute_website_url(self):
        for record in self:
            record.website_url = PAGE_URL

    #--------------------------------------------------------------------------
    # Review workflow
    #--------------------------------------------------------------------------

    def _set_reviewed(self, state, feedback):
        """Move to a reviewed state, recording who decided and when."""
        self.write({
            'state': state,
            'reviewed_by': self.env.user.id,
            'reviewed_on': fields.Datetime.now(),
        })
        self._close_review_activities(feedback)

    def _close_review_activities(self, feedback):
        """Clear the review to-dos now that the testimony has been decided on.

        The reviewer who decided gets their own activity marked done under their
        name. The copies sitting with the other reviewers are dropped instead:
        they did not do the work, so marking those done would credit them with
        it, and the chatter already records who decided and what they decided.
        """
        self.activity_feedback([REVIEW_ACTIVITY], user_id=self.env.uid, feedback=feedback)
        self.activity_unlink([REVIEW_ACTIVITY])

    def _check_state(self, allowed, error):
        wrong = self.filtered(lambda record: record.state not in allowed)
        if wrong:
            raise UserError(error)

    def action_submit_for_review(self):
        self._check_state(
            ('draft', 'rejected'),
            _("Only a draft or rejected testimony can be sent for review."),
        )
        self.write({'state': 'to_review'})

    def action_validate(self):
        self._check_state(
            ('draft', 'to_review', 'rejected'),
            _("This testimony is already validated."),
        )
        self._set_reviewed('validated', _("Validated and put on the website."))

    def action_reject(self):
        self._check_state(
            ('draft', 'to_review', 'validated'),
            _("This testimony is already rejected."),
        )
        self._set_reviewed('rejected', _("Rejected, so it stays off the website."))

    def action_reset_to_draft(self):
        self.write({'state': 'draft', 'reviewed_by': False, 'reviewed_on': False})

    def action_open_website(self):
        self.ensure_one()
        return {'type': 'ir.actions.act_url', 'url': PAGE_URL, 'target': 'self'}

    def _schedule_review_activity(self):
        """Tell the reviewers a testimony came in from the website.

        The chatter note is posted whatever happens, so a submission is still
        traceable when nobody has been put in the reviewer group yet.
        """
        reviewers = self.env.ref(REVIEWER_GROUP, raise_if_not_found=False)
        reviewers = reviewers.users.filtered(lambda user: not user.share) if reviewers else self.env['res.users']
        for record in self:
            record.message_post(body=_("Testimony sent from the website by %s.", record.speaker))
            for reviewer in reviewers:
                record.activity_schedule(
                    'mail.mail_activity_data_todo',
                    summary=_("Review this testimony sent from the website"),
                    user_id=reviewer.id,
                )
