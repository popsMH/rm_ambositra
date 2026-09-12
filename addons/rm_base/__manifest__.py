{
    'name': 'Rhema Madagascar Base',
    'version': '18.0.1.0.0',
    'summary': 'Centralized inheritance point for native Odoo model customizations',
    'description': """
Centralizes all _inherit customizations of native Odoo models (res.partner,
res.users, res.company, etc.) for Rhema Madagascar. Feature modules (rm_radio,
rm_donations, ...) depend on this module instead of inheriting native models
directly.
""",
    'author': 'Henintsoa Moria aka Pops',
    'category': 'Custom/Rhema Mada',
    'depends': ['base'],
    'data': [],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
