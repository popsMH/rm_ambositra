{
    'name': 'Rhema Madagascar Malagasy Language',
    'version': '18.0.1.1.0',
    'summary': 'Adds Malagasy (mg_MG) and translates native Odoo vocabulary',
    'description': """
Malagasy language pack
======================

Odoo 18 ships 92 languages and Malagasy is not one of them, so this module
creates the ``res.lang`` record itself and activates it on install.

It also ships Malagasy translations for native Odoo vocabulary in
``i18n/mg.po``. Those entries carry ``#:`` references pointing at other
modules' records (``base``, ``web``, ``mail``, ``website``, ...), which works
because translation import resolves each entry by the XML ID in its own
reference line rather than by the module the PO file lives in.

Code terms are the exception
----------------------------

Terms coming from Python ``_()`` and JavaScript ``_t()`` are loaded per module
at runtime and are only ever read from the module the code lives in. The web
client chrome ("New", "Edit", "Discard", the search panel) and the whole
chatter vocabulary ("Send message", "Log note", "Mark as Read") are
``odoo-javascript`` terms belonging to ``web`` and ``mail``, so no third-party
module can translate them.

Those translations are shipped in ``i18n_core/<module>.po`` and are deployed
to ``<addons_path>/<module>/i18n_extra/mg.po`` by
``tools/deploy_i18n_extra.py``. That path is read by Odoo after the module's
own ``i18n/`` directory and is never used by Odoo-shipped files, so deploying
adds files without modifying anything Odoo ships. See README.md.
""",
    'author': 'Henintsoa Moria aka Pops',
    'category': 'Custom/Rhema Mada',
    'depends': ['base'],
    'data': [
        'data/res_lang_data.xml',
    ],
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
