{
    'name': 'Rhema Madagascar Website',
    'version': '18.0.1.7.0',
    'summary': 'Custom header, footer and home page for the Rhema Madagascar website',
    'description': """
Adds a Rhema Madagascar branded header and footer, selectable from the website
builder's Header/Footer Template option, alongside the standard Odoo templates.

Both are declared inactive so they stay variants rather than fighting Odoo's
own templates, and a post_init_hook selects them on install -- otherwise a
fresh database comes up with the stock Odoo header and footer until someone
ticks the option by hand. Switching template in the builder afterwards is
respected: the hook only runs on install, never on upgrade.

Also provides the home page sections (hero, feature cards, verse of the day) as
website snippets, and uses them as the default home page content.
""",
    'author': 'Henintsoa Moria aka Pops',
    'category': 'Custom/Rhema Mada',
    # The header links to every page of the site by hand, so the modules that
    # serve those pages are dependencies: without them a nav item leads nowhere.
    'depends': ['rm_base', 'rm_bible', 'rm_donations', 'rm_prayer', 'rm_radio', 'website'],
    'data': [
        'views/frontend_to_backend_templates.xml',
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
            'rm_website/static/src/scss/dove_cursor.scss',
            'rm_website/static/src/js/dove_cursor.js',
        ],
    },
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
