from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    rm_donations_contact_phone = fields.Char(
        string='Giving Phone',
        config_parameter='rm_donations.contact_phone',
        help="Number visitors call to give by phone or to ask about a gift. The "
             "giving page hides its call button while this is empty.",
    )
