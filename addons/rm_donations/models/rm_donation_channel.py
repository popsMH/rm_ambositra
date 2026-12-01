from urllib.parse import quote

from odoo import api, fields, models


class RmDonationChannel(models.Model):
    _name = 'rm.donation.channel'
    _description = 'Donation Channel'
    _order = 'kind, sequence, id'

    name = fields.Char(
        required=True, translate=True,
        help="Operator or bank, as shown on the giving page: MVola, Orange Money, BNI...",
    )
    kind = fields.Selection(
        [('mobile_money', 'Mobile Money'), ('bank', 'Bank Account')],
        string='Type', required=True, default='mobile_money',
    )
    account_number = fields.Char(
        string='Number', required=True,
        help="Mobile money number, or the bank account number (RIB) for a bank.",
    )
    account_holder = fields.Char(string='Account Holder', required=True)
    swift = fields.Char(
        string='SWIFT / BIC',
        help="Lets donors abroad send an international transfer. Hidden when empty.",
    )
    ussd_code = fields.Char(
        string='USSD Code',
        help="Menu code a phone dials to open the operator's service, such as #111#. "
             "The page turns it into a button that dials it.",
    )
    ussd_href = fields.Char(compute='_compute_ussd_href')
    instructions = fields.Text(
        translate=True,
        help="Short steps shown on the card, such as which menu to pick.",
    )
    logo = fields.Image(max_width=128, max_height=128)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    @api.depends('ussd_code')
    def _compute_ussd_href(self):
        for channel in self:
            code = (channel.ussd_code or '').replace(' ', '')
            # '#' ends a URL, so a tel: link only dials the code once it is escaped.
            channel.ussd_href = 'tel:%s' % quote(code, safe='*+') if code else ''
