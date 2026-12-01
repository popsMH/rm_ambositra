from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

TEAM_GROUP = 'rm_prayer.group_rm_prayer_team'
REVIEW_ACTIVITY = 'mail.mail_activity_data_todo'


class RmPrayerRequest(models.Model):
    _name = 'rm.prayer.request'
    _description = 'Prayer Request'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc, id desc'

    name = fields.Char(string='Name', required=True, tracking=True)
    phone = fields.Char()
    email = fields.Char()
    town = fields.Char(string='Town / Region')
    request = fields.Text(
        required=True,
        help="What the visitor asked for, as they wrote it. Never shown on the website.",
    )
    source = fields.Selection(
        [('website', 'Website'), ('church', 'Church')],
        required=True, default='church',
    )
    state = fields.Selection(
        [('new', 'To Pray'), ('prayed', 'Prayed For')],
        string='Status', required=True, default='new', copy=False, tracking=True,
    )
    active = fields.Boolean(default=True)

    share_publicly = fields.Boolean(
        string='May Be Shared', tracking=True,
        help="The visitor agreed to have this request shown on the prayer wall. "
             "Without it the request can never be published.",
    )
    wall_text = fields.Text(
        string='Wall Text',
        help="What the prayer wall shows. Starts as the visitor's own words; trim "
             "anything too personal before publishing.",
    )
    public_name = fields.Char(
        compute='_compute_public_name',
        help="First name only, which is all the wall ever shows of the visitor.",
    )
    is_published = fields.Boolean(string='On the Wall', copy=False, tracking=True)
    prayer_count = fields.Integer(
        string='Prayed Along', default=0, readonly=True, copy=False,
        help="How many visitors pressed \"I prayed\" on the wall.",
    )

    @api.depends('name')
    def _compute_public_name(self):
        for prayer in self:
            prayer.public_name = (prayer.name or '').split()[0] if (prayer.name or '').strip() else ''

    @api.constrains('is_published', 'share_publicly', 'wall_text')
    def _check_wall_consent(self):
        for prayer in self.filtered('is_published'):
            if not prayer.share_publicly:
                raise ValidationError(_("Only a request the visitor agreed to share can go on the wall."))
            if not (prayer.wall_text or '').strip():
                raise ValidationError(_("Write the text the wall should show before publishing."))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('share_publicly') and not vals.get('wall_text'):
                vals['wall_text'] = vals.get('request')
        return super().create(vals_list)

    def write(self, vals):
        # Withdrawn consent takes the request off the wall at once.
        if 'share_publicly' in vals and not vals['share_publicly']:
            vals = dict(vals, is_published=False)
        return super().write(vals)

    #--------------------------------------------------------------------------
    # Actions
    #--------------------------------------------------------------------------

    def action_mark_prayed(self):
        self.write({'state': 'prayed'})
        self.activity_feedback([REVIEW_ACTIVITY], user_id=self.env.uid, feedback=_("Prayed for."))
        self.activity_unlink([REVIEW_ACTIVITY])

    def action_reset(self):
        self.write({'state': 'new'})

    def action_publish(self):
        if self.filtered(lambda prayer: not prayer.share_publicly):
            raise UserError(_("Only a request the visitor agreed to share can go on the wall."))
        self.write({'is_published': True})

    def action_unpublish(self):
        self.write({'is_published': False})

    def _notify_team(self):
        """Post the arrival in the chatter and give every team member a to-do.

        The note is posted whatever happens, so a request stays traceable when
        nobody has been put in the prayer team yet.
        """
        group = self.env.ref(TEAM_GROUP, raise_if_not_found=False)
        team = group.users.filtered(lambda user: not user.share) if group else self.env['res.users']
        for prayer in self:
            prayer.message_post(body=_("Prayer request sent from the website by %s.", prayer.name))
            for member in team:
                # The request runs in the visitor's language; the to-do is read by the member.
                summary = prayer.with_context(lang=member.lang)._review_summary()
                prayer.activity_schedule(REVIEW_ACTIVITY, summary=summary, user_id=member.id)

    def _review_summary(self):
        self.ensure_one()
        if self.share_publicly:
            return _("Pray for this request and review it for the wall")
        return _("Pray for this request")
