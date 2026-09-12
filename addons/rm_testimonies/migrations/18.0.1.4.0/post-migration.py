from odoo import SUPERUSER_ID, api

# The five testimonies of the design source that this module used to ship as
# sample data. Dropping the data file is not enough on a database that already
# holds them: they were declared noupdate, and Odoo's clean-up of records gone
# from a module's data explicitly leaves noupdate rows alone.
SAMPLE_XMLIDS = (
    'testimony_darkness_to_light',
    'testimony_healing_prayer',
    'testimony_forgiveness',
    'testimony_provision',
    'testimony_answering_call',
)


def migrate(cr, version):
    """Remove the shipped sample testimonies, leaving the church's own alone."""
    if not version:
        return

    env = api.Environment(cr, SUPERUSER_ID, {})
    data = env['ir.model.data'].search([
        ('module', '=', 'rm_testimonies'),
        ('model', '=', 'rm.testimony'),
        ('name', 'in', SAMPLE_XMLIDS),
    ])
    if not data:
        return

    testimonies = env['rm.testimony'].browse(data.mapped('res_id')).exists()
    testimonies.unlink()
    data.unlink()
