from odoo import _, fields, models
from odoo.exceptions import UserError

PAGE_URL = '/radio'
REVIEWER_GROUP = 'rm_radio.group_rm_radio_reviewer'
REVIEW_ACTIVITY = 'mail.mail_activity_data_todo'


class RmRadioSongRequest(models.Model):
    _name = 'rm.radio.song.request'
    _description = 'Radio Song Request'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc, id desc'
    _rec_name = 'song_title'

    song_title = fields.Char(string='Song', required=True, tracking=True)
    artist = fields.Char(string='Artist / Band')
    message = fields.Text(
        help="The note the visitor sent with their request. Never read on air "
             "unless the team decides to.",
    )

    state = fields.Selection(
        [
            ('new', 'New'),
            ('accepted', 'Accepted'),
            ('rejected', 'Rejected'),
        ],
        string='Status',
        required=True,
        default='new',
        copy=False,
        tracking=True,
        help="What the team decided about the request. Accepting one is a note "
             "for the presenters, not something the page shows.",
    )

    reviewed_by = fields.Many2one('res.users', string='Reviewed by', readonly=True, copy=False)
    reviewed_on = fields.Datetime(string='Reviewed on', readonly=True, copy=False)
    review_note = fields.Text(
        string='Review Note',
        help="Why the request was turned down, or any note the team wants to "
             "keep about it. Never shown on the page.",
    )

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
        """Clear the review to-dos now that the request has been decided on.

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

    def action_accept(self):
        self._check_state(('new', 'rejected'), _("This request is already accepted."))
        self._set_reviewed('accepted', _("Accepted and passed on to the presenters."))

    def action_reject(self):
        self._check_state(('new', 'accepted'), _("This request is already rejected."))
        self._set_reviewed('rejected', _("Turned down, so it does not go on air."))

    def action_reset_to_new(self):
        self.write({'state': 'new', 'reviewed_by': False, 'reviewed_on': False})

    def action_open_website(self):
        self.ensure_one()
        return {'type': 'ir.actions.act_url', 'url': PAGE_URL, 'target': 'self'}

    def _schedule_review_activity(self):
        """Tell the reviewers a request came in from the website.

        The chatter note is posted whatever happens, so a request is still
        traceable when nobody has been put in the reviewer group yet.
        """
        reviewers = self.env.ref(REVIEWER_GROUP, raise_if_not_found=False)
        reviewers = reviewers.users.filtered(lambda user: not user.share) if reviewers else self.env['res.users']
        for record in self:
            record.message_post(body=_("Song requested from the website: %s.", record.song_title))
            for reviewer in reviewers:
                record.activity_schedule(
                    REVIEW_ACTIVITY,
                    summary=_("Review this song request sent from the website"),
                    user_id=reviewer.id,
                )
