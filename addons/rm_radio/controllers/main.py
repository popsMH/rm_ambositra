from odoo import _, http
from odoo.http import request

MAX_LENGTHS = {
    'song_title': 120,
    'artist': 120,
    'message': 1000,
}


class RmRadioController(http.Controller):
    """Endpoints backing the radio snippet.

    The schedule is rendered client side so the snippet keeps working after the
    website builder flattens the page arch: only the static shell is ever saved,
    the programs themselves always come from this route.

    Both routes run sudo because visitors are public users and the models grant
    them no right: keeping the requests still under review out of reach is what
    that is for.
    """

    @http.route('/radio/schedule', type='json', auth='public', website=True, readonly=True)
    def radio_schedule(self):
        programs = request.env['rm.radio.program'].sudo()
        live = programs._now_playing()
        return {
            'schedule': [{
                'id': program.id,
                'time': self._format_slot(program.start_time),
                'program': program.name,
                'host': program.host or '',
                'is_live': program == live,
            } for program in programs._today_schedule()],
            'now_playing': {
                'name': live.name,
                'host': live.host or '',
                'description': live.description or '',
            } if live else None,
        }

    @http.route('/radio/request-song', type='json', auth='public', website=True, methods=['POST'])
    def radio_request_song(self, song_title=None, artist=None, message=None, **kwargs):
        values = {
            'song_title': (song_title or '').strip(),
            'artist': (artist or '').strip(),
            'message': (message or '').strip(),
        }
        if not values['song_title']:
            return {'error': _("Please tell us which song you would like to hear.")}
        for field, limit in MAX_LENGTHS.items():
            if len(values[field]) > limit:
                return {'error': _("Your request is too long. Please shorten it.")}

        record = request.env['rm.radio.song.request'].sudo().create(values)
        record._schedule_review_activity()
        return {'success': True}

    def _format_slot(self, hour):
        """A start time as the visitor's language writes it.

        Malagasy tells the morning from the afternoon the way English does, with
        a word after a twelve-hour clock, and that is not what the locale data
        holds for it. The whole pattern is therefore one translatable term: a
        language written on a 24-hour clock translates it to "%(time24)s" alone
        and the period never appears.
        """
        whole = int(hour)
        minute = round((hour - whole) * 60)
        return _(
            "%(time12)s %(period)s",
            time12='%d:%02d' % (whole % 12 or 12, minute),
            time24='%02d:%02d' % (whole, minute),
            period=_("AM") if whole < 12 else _("PM"),
        )
