from odoo import _, fields, http
from odoo.http import request

MAX_LENGTHS = {
    'name': 80,
    'phone': 32,
    'email': 120,
    'town': 80,
    'reference': 80,
    'message': 2000,
}
REQUEST_TYPES = ('gift', 'callback')


class RmDonationsController(http.Controller):
    """Endpoints backing the giving snippet.

    The channels are rendered client side so the numbers on the page always
    come from the backend: a page saved in the website builder never keeps a
    frozen copy of an account number the church has since changed.

    The notice route runs sudo because visitors are public users and the model
    grants them no right; it is what keeps the donors' details out of reach.
    """

    @http.route('/fanomezana/info', type='json', auth='public', website=True, readonly=True)
    def donation_info(self):
        env = request.env
        channels = env['rm.donation.channel'].sudo().search([])
        purposes = env['rm.donation.purpose'].sudo().search([])
        currency = env.company.currency_id
        return {
            'channels': [{
                'id': channel.id,
                'kind': channel.kind,
                'name': channel.name,
                'number': channel.account_number,
                'holder': channel.account_holder,
                'swift': channel.swift or '',
                'ussd': channel.ussd_code or '',
                'ussd_href': channel.ussd_href,
                'instructions': channel.instructions or '',
                'logo': '/web/image/rm.donation.channel/%s/logo/64x64' % channel.id if channel.logo else '',
            } for channel in channels],
            'purposes': [{
                'id': purpose.id,
                'name': purpose.name,
                'description': purpose.description or '',
            } for purpose in purposes],
            'phone': env['ir.config_parameter'].sudo().get_param('rm_donations.contact_phone') or '',
            'currency': currency.symbol or currency.name,
        }

    @http.route('/fanomezana/notice', type='json', auth='public', website=True, methods=['POST'])
    def donation_notice(self, request_type=None, name=None, phone=None, email=None, town=None,
                        amount=None, channel_id=None, purpose_id=None, reference=None,
                        date=None, message=None, **kwargs):
        values = {
            'name': (name or '').strip(),
            'phone': (phone or '').strip(),
            'email': (email or '').strip(),
            'town': (town or '').strip(),
            'reference': (reference or '').strip(),
            'message': (message or '').strip(),
        }
        if request_type not in REQUEST_TYPES or not values['name'] or not values['phone']:
            return {'error': _("Please fill in all the required fields.")}
        for field, limit in MAX_LENGTHS.items():
            if len(values[field]) > limit:
                return {'error': _("Your message is too long. Please shorten it.")}

        try:
            amount = float(amount or 0)
        except (TypeError, ValueError):
            amount = -1
        if amount < 0 or (request_type == 'gift' and not amount):
            return {'error': _("Please enter the amount you sent.")}

        channel = self._active_record('rm.donation.channel', channel_id)
        if request_type == 'gift' and not channel:
            return {'error': _("Please choose how you sent your gift.")}

        vals = {
            'request_type': request_type,
            'donor_name': values['name'],
            'phone': values['phone'],
            'email': values['email'],
            'town': values['town'],
            'amount': amount,
            'channel_id': channel.id,
            'purpose_id': self._active_record('rm.donation.purpose', purpose_id).id,
            'transaction_ref': values['reference'],
            'message': values['message'],
            'source': 'website',
        }
        if request_type == 'gift' and date:
            # A date input always sends ISO; anything else is dropped, not refused.
            try:
                vals['gift_date'] = fields.Date.to_date(date)
            except ValueError:
                pass

        notice = request.env['rm.donation.notice'].sudo().create(vals)
        notice._notify_officers()
        return {'success': True}

    def _active_record(self, model, record_id):
        """Browse an active record from an id sent by the page, empty otherwise."""
        try:
            record_id = int(record_id or 0)
        except (TypeError, ValueError):
            record_id = 0
        if not record_id:
            return request.env[model]
        return request.env[model].sudo().search([('id', '=', record_id)], limit=1)
