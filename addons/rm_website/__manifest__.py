{
    'name': 'Rhema Madagascar Website',
    'version': '18.0.1.3.0',
    'summary': 'Custom header, footer and home page for the Rhema Madagascar website',
    'description': """
Adds a Rhema Madagascar branded header and footer, selectable from the website
builder's Header/Footer Template option, alongside the standard Odoo templates.

Also provides the home page sections (hero, feature cards, verse of the day) as
website snippets, and uses them as the default home page content.
""",
    'author': 'Henintsoa Moria aka Pops',
    'category': 'Custom/Rhema Mada',
    # The header links to every page of the site by hand, so the modules that
    # serve those pages are dependencies: without them a nav item leads nowhere.
    'depends': ['rm_base', 'rm_bible', 'rm_radio', 'website'],
    'data': [
        'views/header_templates.xml',
        'views/footer_templates.xml',
        'views/homepage_templates.xml',
        'views/snippets.xml',
        'views/snippet_options.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'rm_website/static/src/scss/rm_website.scss',
            'rm_website/static/src/js/verse_of_the_day.js',
        ],
    },
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
