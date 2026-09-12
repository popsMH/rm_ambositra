"""Load the shipped Bibles on an existing install, as post_init_hook does on a new one."""
from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    # `text` stops being a translated field in this version. Odoo does convert the
    # jsonb column back to plain text on its own, but only after the post
    # migration step, so the corpus would otherwise be written into a column that
    # is still jsonb. Converting here keeps the load independent of that ordering,
    # and is a no-op once the column is already text.
    cr.execute("""
        SELECT data_type FROM information_schema.columns
         WHERE table_name = 'rm_bible_verse' AND column_name = 'text'
    """)
    row = cr.fetchone()
    if row and row[0] == 'jsonb':
        cr.execute("""
            ALTER TABLE rm_bible_verse
            ALTER COLUMN text TYPE text USING text ->> 'en_US'
        """)

    env = api.Environment(cr, SUPERUSER_ID, {})
    env['rm.bible.version'].search([]).action_load_corpus()
