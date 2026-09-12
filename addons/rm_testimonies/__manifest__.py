{
    'name': 'Rhema Madagascar Testimonies',
    'version': '18.0.1.4.0',
    'summary': 'Testimonies app: moderation workflow and the public audio page',
    'description': """
Adds the Testimonies app and the /fijoroana-vavolombelona page it feeds.

A visitor sends a testimony from the website and it arrives in the app's To
Review list, never on the page. A reviewer reads it there and validates or
rejects it, and only a validated testimony is listed publicly. The church can
also record a testimony itself, from draft through to validation.

Each submission logs a note in the record's chatter and raises an activity for
every reviewer, so nothing sits unnoticed.
""",
    'author': 'Henintsoa Moria aka Pops',
    'category': 'Custom/Rhema Mada',
    'depends': ['rm_base', 'website', 'mail'],
    'data': [
        'security/rm_testimonies_groups.xml',
        'security/ir.model.access.csv',
        'views/rm_testimony_views.xml',
        'views/testimonies_templates.xml',
        'views/snippets.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'rm_testimonies/static/src/scss/rm_testimonies.scss',
            'rm_testimonies/static/src/js/testimonies.js',
        ],
        'web.assets_backend': [
            'rm_testimonies/static/src/js/audio_field.js',
            'rm_testimonies/static/src/xml/audio_field.xml',
        ],
    },
    'external_dependencies': {
        # Reads the length of an uploaded recording. The browser measures files
        # chosen in a form on its own, so a missing mutagen only means records
        # written another way keep an empty duration.
        'python': ['mutagen'],
    },
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
