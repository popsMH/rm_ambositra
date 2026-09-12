from odoo import SUPERUSER_ID, api

# The seven slots of the design source that this module used to ship as sample
# data. Dropping the data file is not enough on a database that already holds
# them: they were declared noupdate, and Odoo's clean-up of records gone from a
# module's data explicitly leaves noupdate rows alone.
SAMPLE_XMLIDS = (
    'program_morning_worship',
    'program_prayer_praise',
    'program_womens_hour',
    'program_testimony_hour',
    'program_evening_worship',
    'program_bible_study',
    'program_night_prayer',
)


def migrate(cr, version):
    """Remove the shipped sample programs, leaving the church's own alone."""
    if not version:
        return

    env = api.Environment(cr, SUPERUSER_ID, {})
    data = env['ir.model.data'].search([
        ('module', '=', 'rm_radio'),
        ('model', '=', 'rm.radio.program'),
        ('name', 'in', SAMPLE_XMLIDS),
    ])
    if not data:
        return

    programs = env['rm.radio.program'].browse(data.mapped('res_id')).exists()
    programs.unlink()
    data.unlink()
