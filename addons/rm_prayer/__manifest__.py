{
    'name': 'Rhema Madagascar Prayer Requests',
    'version': '18.0.1.0.2',
    'summary': 'Prayer request form, the prayer team follow-up and an optional public prayer wall',
    'description': """
Adds the Prayer app and the /vavaka page it feeds.

A visitor sends a prayer request from the website and it reaches the prayer
team, who get an activity for it and mark it once prayed for.

A visitor may also ask for the request to be shared on the prayer wall so the
community can pray along. Nothing reaches the wall on its own: a team member
reviews the wording, which is kept apart from the original request so it can
be trimmed of anything too personal, then publishes it. The wall only ever
shows the first name, and counts the visitors who pressed "I prayed".
""",
    'author': 'Henintsoa Moria aka Pops',
    'category': 'Custom/Rhema Mada',
    'depends': ['rm_base', 'website', 'mail'],
    'data': [
        'security/rm_prayer_groups.xml',
        'security/ir.model.access.csv',
        'views/rm_prayer_request_views.xml',
        'views/prayer_templates.xml',
        'views/snippets.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'rm_prayer/static/src/scss/rm_prayer.scss',
            'rm_prayer/static/src/js/prayer.js',
        ],
    },
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
