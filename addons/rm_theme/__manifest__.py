# Part of rm_theme. See LICENSE file for full copyright and licensing details.
{
    'name': "Rhema Ambositra Backend Theme",
    'summary': "Enterprise-style home menu for the Odoo 18 Community backend",
    'description': """
Replaces the default apps dropdown in the backend navbar with a full-page home
menu showing a searchable, keyboard-navigable grid of app icons, and makes it
the landing view at /odoo.

Built from scratch against the public ``web`` module APIs. No web_enterprise
code is copied or reproduced.
""",
    'author': "Rhema Ambositra",
    'category': 'Theme/Backend',
    'version': '18.0.2.0.1',
    'license': 'LGPL-3',
    'depends': ['web'],
    'data': [
        'data/home_menu_action.xml',
    ],
    'assets': {
        # Brand variable overrides must be PREPENDED: web's own
        # primary_variables.scss is listed first in this bundle and assigns
        # with `!default`, so an appended override would never take effect.
        'web._assets_primary_variables': [
            ('prepend', 'rm_theme/static/src/scss/primary_variables.scss'),
        ],
        'web.assets_backend': [
            'rm_theme/static/src/components/apps_menu/apps_menu.scss',
            'rm_theme/static/src/components/apps_menu/apps_menu.js',
            'rm_theme/static/src/components/apps_menu/apps_menu.xml',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}
