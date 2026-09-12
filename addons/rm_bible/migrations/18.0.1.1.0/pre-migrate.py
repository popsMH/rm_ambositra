"""Drop the sample verses of 1.0.0 before rm.bible.verse gains its version column.

Those rows predate rm.bible.version, so they cannot be given the now required
version_id; the full corpora replace them in post-migrate anyway.
"""


def migrate(cr, version):
    cr.execute("DELETE FROM rm_bible_verse")
    cr.execute("""
        DELETE FROM ir_model_data
         WHERE module = 'rm_bible' AND model = 'rm.bible.verse'
    """)
