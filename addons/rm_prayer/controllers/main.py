from odoo import _, http
from odoo.http import request
from odoo.tools import format_date

WALL_LIMIT = 60
DATE_FORMAT = 'MMM d, y'
MAX_LENGTHS = {
    'name': 80,
    'phone': 32,
    'email': 120,
    'town': 80,
    'request': 3000,
}


class RmPrayerController(http.Controller):
    """Endpoints backing the prayer snippet.

    The wall is rendered client side so a page saved in the website builder
    never keeps a frozen copy of it. Every route runs sudo because visitors
    are public users with no right on the model: these routes are what keep
    unpublished requests, and the contact details on all of them, out of reach.
    """

    @http.route('/vavaka/wall', type='json', auth='public', website=True, readonly=True)
    def prayer_wall(self):
        prayers = request.env['rm.prayer.request'].sudo().search(
            [('is_published', '=', True), ('share_publicly', '=', True)], limit=WALL_LIMIT,
        )
        return {
            'prayers': [{
                'id': prayer.id,
                'name': prayer.public_name,
                'text': prayer.wall_text or '',
                'date': format_date(request.env, prayer.create_date, date_format=DATE_FORMAT),
                'count': prayer.prayer_count,
            } for prayer in prayers],
        }

    @http.route('/vavaka/submit', type='json', auth='public', website=True, methods=['POST'])
    def prayer_submit(self, name=None, phone=None, email=None, town=None, prayer=None,
                      share=None, **kwargs):
        values = {
            'name': (name or '').strip(),
            'phone': (phone or '').strip(),
            'email': (email or '').strip(),
            'town': (town or '').strip(),
            'request': (prayer or '').strip(),
        }
        if not values['name'] or not values['request']:
            return {'error': _("Please fill in all the required fields.")}
        for field, limit in MAX_LENGTHS.items():
            if len(values[field]) > limit:
                return {'error': _("Your request is too long. Please shorten it.")}

        record = request.env['rm.prayer.request'].sudo().create({
            **values,
            'share_publicly': share in (True, 'on', '1', 'true'),
            'source': 'website',
        })
        record._notify_team()
        return {'success': True}

    @http.route('/vavaka/prayed/<int:prayer_id>', type='json', auth='public', website=True,
                methods=['POST'])
    def prayer_prayed(self, prayer_id):
        """Count one more visitor praying along with a request on the wall.

        The page remembers which requests a visitor already counted, so a
        reload does not count them twice; this is a show of support, not a
        figure anything depends on.
        """
        prayer = request.env['rm.prayer.request'].sudo().search(
            [('id', '=', prayer_id), ('is_published', '=', True)], limit=1,
        )
        if not prayer:
            raise request.not_found()
        # Incremented in SQL so two visitors pressing at once both count.
        request.env.cr.execute(
            "UPDATE rm_prayer_request SET prayer_count = COALESCE(prayer_count, 0) + 1 WHERE id = %s RETURNING prayer_count",
            [prayer.id],
        )
        count = request.env.cr.fetchone()[0]
        prayer.invalidate_recordset(['prayer_count'])
        return {'count': count}
