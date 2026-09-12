import base64
import mimetypes

from odoo import _, http
from odoo.http import request
from odoo.tools import format_date

LIST_LIMIT = 60
DATE_FORMAT = 'MMM d, y'
DEFAULT_AUDIO_MIMETYPE = 'audio/mpeg'

# What a visitor may attach. Enforced by the route itself as well, so an
# oversized body is refused before it is read into memory.
MAX_AUDIO_BYTES = 10 * 1024 * 1024
ALLOWED_AUDIO_EXTENSIONS = ('.mp3', '.m4a', '.mp4', '.aac', '.ogg', '.oga', '.opus', '.wav', '.webm')
MAX_LENGTHS = {
    'name': 100,
    'speaker': 80,
    'phone': 32,
    'town': 80,
    'testimony': 5000,
}
REQUIRED = ('name', 'speaker', 'phone', 'testimony')


class RmTestimoniesController(http.Controller):
    """Endpoints backing the testimonies snippet.

    The list is rendered client side so the snippet keeps working after the
    website builder flattens the page arch: only the static shell is ever
    saved, the testimonies themselves always come from these routes.

    Every route runs sudo because visitors are public users and the model
    grants them no right: keeping the testimonies still under review, and the
    phone numbers they carry, out of reach is what these routes are for.
    """

    @http.route('/fijoroana-vavolombelona/list', type='json', auth='public', website=True, readonly=True)
    def testimonies_list(self):
        testimonies = request.env['rm.testimony'].sudo().search(
            [('state', '=', 'validated')], limit=LIST_LIMIT,
        )
        return {
            'testimonies': [{
                'id': testimony.id,
                'title': testimony.name,
                'speaker': testimony.speaker,
                'description': testimony.description or '',
                'date': format_date(request.env, testimony.date, date_format=DATE_FORMAT),
                'duration': testimony.duration_display,
                'audio_src': testimony.audio_src,
            } for testimony in testimonies],
        }

    @http.route('/fijoroana-vavolombelona/audio/<int:testimony_id>', type='http',
                auth='public', website=True, readonly=True)
    def testimony_audio(self, testimony_id, **kwargs):
        testimony = request.env['rm.testimony'].sudo().browse(testimony_id).exists()
        if not testimony or not testimony.audio_file:
            raise request.not_found()
        # Validated testimonies are for everyone; anything still under review is
        # only for staff who may read the record, so a reviewer can listen to a
        # submission before deciding on it.
        if testimony.state != 'validated' and not testimony.with_env(request.env).has_access('read'):
            raise request.not_found()
        # The type is taken from the uploaded name rather than from the bytes:
        # Odoo sniffs a RIFF header as image/webp, which no browser will play.
        mimetype = mimetypes.guess_type(testimony.audio_filename or '')[0]
        if not mimetype or not mimetype.startswith('audio/'):
            mimetype = DEFAULT_AUDIO_MIMETYPE
        stream = request.env['ir.binary']._get_stream_from(
            testimony, 'audio_file', filename_field='audio_filename', mimetype=mimetype,
        )
        return stream.get_response(as_attachment=False)

    # multipart rather than JSON so the recording travels as bytes instead of
    # a third larger base64 string, and max_content_length lets werkzeug refuse
    # an oversized body up front.
    @http.route('/fijoroana-vavolombelona/submit', type='http', auth='public', website=True,
                methods=['POST'], max_content_length=MAX_AUDIO_BYTES + 512 * 1024)
    def testimony_submit(self, name=None, phone=None, title=None, testimony=None,
                         town=None, duration=None, audio=None, **kwargs):
        values = {
            'name': (title or '').strip(),
            'speaker': (name or '').strip(),
            'phone': (phone or '').strip(),
            'town': (town or '').strip(),
            'testimony': (testimony or '').strip(),
        }
        if not all(values[field] for field in REQUIRED):
            return self._error(_("Please fill in all the required fields."))
        for field, limit in MAX_LENGTHS.items():
            if len(values[field]) > limit:
                return self._error(_("Your submission is too long. Please shorten it."))

        vals = {
            'name': values['name'],
            'speaker': values['speaker'],
            'description': values['testimony'],
            'submitter_phone': values['phone'],
            'submitter_town': values['town'],
            'source': 'visitor',
            # 'to_review' rather than the model's 'draft' default: what a visitor
            # sends is waiting for the church, not a half-written record of theirs.
            'state': 'to_review',
        }

        if audio is not None and getattr(audio, 'filename', ''):
            try:
                vals.update(self._audio_values(audio, duration))
            except ValueError as error:
                return self._error(str(error))

        record = request.env['rm.testimony'].sudo().create(vals)
        record._schedule_review_activity()
        return request.make_json_response({'success': True})

    def _error(self, message):
        return request.make_json_response({'error': message})

    def _audio_values(self, upload, duration):
        """Validate an attached recording and return the fields that hold it.

        :raises ValueError: with the wording shown to the visitor.
        """
        filename = upload.filename
        if not filename.lower().endswith(ALLOWED_AUDIO_EXTENSIONS):
            raise ValueError(_("That file is not an audio recording we can accept."))

        content = upload.read(MAX_AUDIO_BYTES + 1)
        if not content:
            raise ValueError(_("The recording could not be read. Please try again."))
        if len(content) > MAX_AUDIO_BYTES:
            raise ValueError(_(
                "The recording is larger than %s MB. Please send a shorter one.",
                MAX_AUDIO_BYTES // (1024 * 1024),
            ))

        vals = {
            'audio_file': base64.b64encode(content),
            'audio_filename': filename[:120],
        }
        # The browser measured the file before sending it; the model falls back
        # to reading the bytes itself when that value is missing or nonsense.
        try:
            measured = int(float(duration))
        except (TypeError, ValueError):
            measured = 0
        if 0 < measured < 24 * 3600:
            vals['duration'] = measured
        return vals
