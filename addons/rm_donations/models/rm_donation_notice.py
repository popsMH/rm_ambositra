from odoo import _, fields, models
from odoo.exceptions import UserError

OFFICER_GROUP = 'rm_donations.group_rm_donation_officer'
REVIEW_ACTIVITY = 'mail.mail_activity_data_todo'


class RmDonationNotice(models.Model):
    _name = 'rm.donation.notice'
    _description = 'Donation Notice'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc, id desc'
    _rec_name = 'donor_name'

    request_type = fields.Selection(
        [('gift', 'Gift Made'), ('callback', 'Call Back')],
        string='Request', required=True, default='gift', tracking=True,
        help="Gift Made: the visitor already sent money and tells the church so it "
             "can be checked. Call Back: the visitor asks to be called to arrange "
             "a gift by phone or by a separate statement.",
    )
    state = fields.Selection(
        [('new', 'To Process'), ('confirmed', 'Confirmed'), ('cancelled', 'Cancelled')],
        string='Status', required=True, default='new', copy=False, tracking=True,
        help="Confirmed means the money was found on the account for a gift, or "
             "that the visitor was called back for a call-back request.",
    )

    donor_name = fields.Char(string='Name', required=True, tracking=True)
    phone = fields.Char(required=True)
    email = fields.Char()
    town = fields.Char(string='Town / Region')

    currency_id = fields.Many2one(
        'res.currency', required=True, default=lambda self: self.env.company.currency_id,
    )
    amount = fields.Monetary(tracking=True)
    channel_id = fields.Many2one('rm.donation.channel', string='Sent Through', tracking=True)
    purpose_id = fields.Many2one('rm.donation.purpose', string='Purpose')
    transaction_ref = fields.Char(
        string='Transaction Reference',
        help="Reference the operator or the bank gave the donor, to find the "
             "payment on the statement.",
    )
    gift_date = fields.Date(string='Date Sent')
    message = fields.Text()

    source = fields.Selection(
        [('website', 'Website'), ('church', 'Church')],
        required=True, default='church',
    )
    processed_by = fields.Many2one('res.users', readonly=True, copy=False)
    processed_on = fields.Datetime(readonly=True, copy=False)
    internal_note = fields.Text(
        help="What the team found or agreed with the donor. Never shown on the website.",
    )

    _sql_constraints = [
        ('amount_positive', 'CHECK(amount >= 0)', "The amount cannot be negative."),
    ]

    #--------------------------------------------------------------------------
    # Workflow
    #--------------------------------------------------------------------------

    def _set_processed(self, state, feedback):
        self.write({
            'state': state,
            'processed_by': self.env.user.id,
            'processed_on': fields.Datetime.now(),
        })
        self.activity_feedback([REVIEW_ACTIVITY], user_id=self.env.uid, feedback=feedback)
        self.activity_unlink([REVIEW_ACTIVITY])

    def action_confirm(self):
        if self.filtered(lambda notice: notice.state != 'new'):
            raise UserError(_("Only a notice still to process can be confirmed."))
        self._set_processed('confirmed', _("Confirmed."))

    def action_cancel(self):
        if self.filtered(lambda notice: notice.state == 'cancelled'):
            raise UserError(_("This notice is already cancelled."))
        self._set_processed('cancelled', _("Cancelled."))

    def action_reset(self):
        self.write({'state': 'new', 'processed_by': False, 'processed_on': False})

    def _notify_officers(self):
        """Post the arrival in the chatter and give every officer a to-do.

        The note is posted whatever happens, so a notice stays traceable when
        nobody has been put in the officer group yet.
        """
        group = self.env.ref(OFFICER_GROUP, raise_if_not_found=False)
        officers = group.users.filtered(lambda user: not user.share) if group else self.env['res.users']
        for notice in self:
            if notice.request_type == 'gift':
                body = _("Gift notice sent from the website by %s.", notice.donor_name)
            else:
                body = _("%s asks to be called back about a gift.", notice.donor_name)
            notice.message_post(body=body)
            for officer in officers:
                # The request runs in the visitor's language; the to-do is read by the officer.
                summary = notice.with_context(lang=officer.lang)._review_summary()
                notice.activity_schedule(REVIEW_ACTIVITY, summary=summary, user_id=officer.id)

    def _review_summary(self):
        self.ensure_one()
        if self.request_type == 'gift':
            return _("Check this gift on the account")
        return _("Call this donor back")
