from odoo import fields, models
from odoo.addons.base.models.res_partner import _tz_get

from .rm_radio_program import DEFAULT_TZ, TZ_PARAM


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    rm_radio_stream_url = fields.Char(
        string='Stream URL',
        config_parameter='rm_radio.stream_url',
        help="Address of the live audio stream the player opens. The page shows "
             "no player until this is filled in.",
    )
    rm_radio_station_name = fields.Char(
        string='Radio Name',
        config_parameter='rm_radio.station_name',
        help="What the station is called. Titles the radio page and names the small "
             "player that follows visitors from page to page. The page keeps its own "
             "wording while this is empty.",
    )
    rm_radio_facebook_url = fields.Char(
        string='Facebook Page',
        config_parameter='rm_radio.facebook_url',
    )
    rm_radio_youtube_url = fields.Char(
        string='YouTube Channel',
        config_parameter='rm_radio.youtube_url',
    )
    # The same list the timezone on a user's form offers, so there is one set of
    # names across the database and no way to save one the schedule cannot read.
    rm_radio_timezone = fields.Selection(
        _tz_get,
        string='Station Timezone',
        config_parameter=TZ_PARAM,
        default=DEFAULT_TZ,
        help="Timezone the schedule is read against, so the program on air is the "
             "one on the church's clock rather than the visitor's.",
    )
