import logging

_logger = logging.getLogger(__name__)

LANG_CODE = 'mg_MG'
MODULE = 'rm_lang_mg'


def post_init_hook(env):
    """Activate Malagasy, then load this module's own translation file.

    ``_activate_and_install_lang`` only calls ``toggle_active()`` when the
    language is inactive, so re-running on an upgrade is a no-op.

    The explicit ``_load_module_terms`` is not redundant. Activating a language
    makes ``res.lang.toggle_active()`` sweep the installed modules, but it
    searches ``[('state', '=', 'installed')]`` and a post_init_hook runs before
    the module's state is written (odoo/modules/loading.py: hook at ~244,
    state='installed' at ~297). This module is still 'to install' at that point,
    so the sweep skips it and the native-vocabulary translations in i18n/mg.po
    never load. Loading them here by name sidesteps the state check.
    """
    lang = env['res.lang']._activate_and_install_lang(LANG_CODE)
    if not lang:
        _logger.warning("%s not found; data/res_lang_data.xml did not load.", LANG_CODE)
        return

    env['ir.module.module']._load_module_terms([MODULE], [LANG_CODE])
    _logger.info("%s is active and %s translations are loaded.", LANG_CODE, MODULE)
