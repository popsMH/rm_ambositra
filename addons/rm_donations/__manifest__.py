{
    'name': 'Rhema Madagascar Donations',
    'version': '18.0.1.0.5',
    'summary': 'Giving page: mobile money and bank details, gift notices and call-back requests',
    'description': """
Adds the Donations app and the /fanomezana page it feeds.

The page lists the ways to give: mobile money numbers and bank accounts, kept
in rm.donation.channel and editable from Donations > Configuration, so the
church changes a number without a deploy. No money passes through Odoo: the
visitor sends it with their own operator or bank. A floating Give button on
every page of the site leads there.

A visitor can then tell the church about a gift they made, or ask to be called
back to arrange one by phone or by a separate statement. Either arrives in
rm.donation.notice as To Process, and every officer gets an activity so
nothing sits unnoticed.

Online payment is left to a separate payment provider module.
""",
    'author': 'Henintsoa Moria aka Pops',
    'category': 'Custom/Rhema Mada',
    'depends': ['rm_base', 'website', 'mail'],
    'data': [
        'security/rm_donations_groups.xml',
        'security/ir.model.access.csv',
        'data/rm_donation_purpose_data.xml',
        'views/rm_donation_notice_views.xml',
        'views/rm_donation_channel_views.xml',
        'views/rm_donation_purpose_views.xml',
        'views/res_config_settings.xml',
        'views/donation_templates.xml',
        'views/give_button_templates.xml',
        'views/snippets.xml',
        'views/rm_donations_menus.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'rm_donations/static/src/scss/rm_donations.scss',
            'rm_donations/static/src/js/donation.js',
        ],
    },
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
