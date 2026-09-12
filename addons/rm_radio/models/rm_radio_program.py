import logging

import pytz

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)

TZ_PARAM = 'rm_radio.timezone'
DEFAULT_TZ = 'Indian/Antananarivo'

EVERY_DAY = 'all'
WEEKDAYS = [
    (EVERY_DAY, 'Every day'),
    ('0', 'Monday'),
    ('1', 'Tuesday'),
    ('2', 'Wednesday'),
    ('3', 'Thursday'),
    ('4', 'Friday'),
    ('5', 'Saturday'),
    ('6', 'Sunday'),
]


class RmRadioProgram(models.Model):
    _name = 'rm.radio.program'
    _description = 'Radio Program'
    _order = 'start_time, sequence, id'

    name = fields.Char(string='Program', required=True, translate=True)
    host = fields.Char(help="Who presents the program, shown under its name on the page.")
    weekday = fields.Selection(
        WEEKDAYS,
        string='Day',
        required=True,
        default=EVERY_DAY,
        help="Day the program is on. A program set to every day is part of every "
             "schedule; one set to a weekday only shows on that day.",
    )
    start_time = fields.Float(string='Start', required=True, default=6.0)
    end_time = fields.Float(
        string='End',
        required=True,
        default=9.0,
        help="An end earlier than the start means the program runs past midnight, "
             "so a night slot needs no splitting in two.",
    )
    description = fields.Text(
        translate=True,
        help="Shown on the page while the program is on air.",
    )
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    is_live = fields.Boolean(string='On Air', compute='_compute_is_live')

    _sql_constraints = [
        ('times_differ', 'CHECK(start_time != end_time)',
         "A program cannot start and end at the same time."),
        ('start_time_in_day', 'CHECK(start_time >= 0 AND start_time < 24)',
         "The start time must be a time of day."),
        ('end_time_in_day', 'CHECK(end_time >= 0 AND end_time < 24)',
         "The end time must be a time of day."),
    ]

    @api.constrains('weekday', 'start_time', 'end_time')
    def _check_no_overlap(self):
        """Keep one program on air at a time, so the page never has to choose.

        A program set to every day is compared against every weekday's programs,
        since it shares the air with all of them.
        """
        for record in self:
            others = self.search([('id', '!=', record.id)])
            for other in others:
                if EVERY_DAY not in (record.weekday, other.weekday) and record.weekday != other.weekday:
                    continue
                if record._overlaps(other):
                    raise ValidationError(_(
                        "%(name)s overlaps with %(other)s, which is already on air then.",
                        name=record.name, other=other.name,
                    ))

    def _intervals(self):
        """The program as one or two spans inside a single day.

        A slot running past midnight is cut in two here rather than in every
        caller, so comparing and matching stay plain interval arithmetic.
        """
        self.ensure_one()
        if self.start_time < self.end_time:
            return [(self.start_time, self.end_time)]
        return [(self.start_time, 24.0), (0.0, self.end_time)]

    def _overlaps(self, other):
        self.ensure_one()
        return any(
            mine[0] < theirs[1] and theirs[0] < mine[1]
            for mine in self._intervals()
            for theirs in other._intervals()
        )

    def _covers(self, hour):
        self.ensure_one()
        return any(start <= hour < end for start, end in self._intervals())

    @api.depends('start_time', 'end_time', 'weekday')
    def _compute_is_live(self):
        live = self._now_playing()
        for record in self:
            record.is_live = record == live

    #--------------------------------------------------------------------------
    # Schedule
    #--------------------------------------------------------------------------

    @api.model
    def _local_now(self):
        """Now at the station, whatever timezone the visitor is reading from.

        The schedule is the church's own timetable, so it is read against the
        station's clock rather than the browser's or the server's.
        """
        name = self.env['ir.config_parameter'].sudo().get_param(TZ_PARAM) or DEFAULT_TZ
        try:
            timezone = pytz.timezone(name)
        except pytz.UnknownTimeZoneError:
            _logger.warning("%s is not a known timezone, falling back to %s.", name, DEFAULT_TZ)
            timezone = pytz.timezone(DEFAULT_TZ)
        return pytz.utc.localize(fields.Datetime.now()).astimezone(timezone)

    @api.model
    def _today_schedule(self):
        """The programs on air today, in the order they run."""
        now = self._local_now()
        return self.search([('weekday', 'in', (EVERY_DAY, str(now.weekday())))])

    @api.model
    def _now_playing(self):
        """The program on air right now, empty when the schedule has a gap.

        A program running past midnight is matched against yesterday's weekday
        too: at one in the morning it is still yesterday's evening slot playing.
        """
        now = self._local_now()
        hour = now.hour + now.minute / 60
        today = str(now.weekday())
        yesterday = str((now.weekday() - 1) % 7)
        candidates = self.search([('weekday', 'in', (EVERY_DAY, today, yesterday))])
        for program in candidates:
            wraps = program.start_time > program.end_time
            day = yesterday if (wraps and hour < program.end_time) else today
            if program.weekday not in (EVERY_DAY, day):
                continue
            if program._covers(hour):
                return program
        return self.browse()
