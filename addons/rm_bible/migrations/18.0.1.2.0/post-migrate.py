"""Load the Baiboly Malagasy added in this version.

Every version is reloaded rather than just the new one: the load is idempotent,
takes a few seconds, and keeps this identical to what post_init_hook does.
"""
from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    env['rm.bible.version'].search([]).action_load_corpus()
