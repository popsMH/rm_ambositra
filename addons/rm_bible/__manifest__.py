{
    'name': 'Rhema Madagascar Bible',
    'version': '18.0.1.4.0',
    'summary': 'Bible reader page and the versions, books and verses behind it',
    'description': """
Adds the /baiboly page of the Rhema Madagascar website: a reader that browses
Holy Scripture by book and chapter and searches across verses.

The text lives in the rm.bible.version, rm.bible.book and rm.bible.verse models,
editable from Website > Site > Content. Each version keeps its own wording and
its own versification, and the reader serves the version matching the language
of the page.

Also feeds the verse of the day on the home page: rm.bible.daily.verse holds the
curated pool it is drawn from, editable from Website > Site > Content > Verse of
the Day, where a verse can also be pinned to a date.

Ships the 66 canonical books with three public domain Bibles, loaded on install:
the King James Version for English, the Louis Segond 1910 for French and the
Baiboly Malagasy 1865 for Malagasy.
""",
    'author': 'Henintsoa Moria aka Pops',
    'category': 'Custom/Rhema Mada',
    'depends': ['rm_base', 'website'],
    'data': [
        'security/ir.model.access.csv',
        'data/rm_bible_version_data.xml',
        'data/rm_bible_book_data.xml',
        'data/rm_bible_daily_verse_data.xml',
        'views/rm_bible_views.xml',
        'views/bible_templates.xml',
        'views/snippets.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'rm_bible/static/src/scss/rm_bible.scss',
            'rm_bible/static/src/js/bible_reader.js',
        ],
    },
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
