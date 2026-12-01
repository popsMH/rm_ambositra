from odoo import fields, models


class RmDonationPurpose(models.Model):
    _name = 'rm.donation.purpose'
    _description = 'Donation Purpose'
    _order = 'sequence, id'

    name = fields.Char(required=True, translate=True)
    description = fields.Char(
        translate=True,
        help="One line under the purpose on the giving page.",
    )
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
