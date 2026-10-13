import logging

from odoo.osv import expression

_logger = logging.getLogger(__name__)

# Selected by this module. The header variant also relies on the
# o_no_autohide_menu class its own xpath adds, so website.no_autohide_menu is
# not needed and is left to the options that do use it.
HEADER_ENABLE = ['rm_website.template_header_rhema']
FOOTER_ENABLE = ['rm_website.template_footer_rhema']

# The other buttons of the same we-select in website.snippet_options. Picking a
# variant in the builder disables the views of every sibling button, so the hook
# has to do the same or two templates end up patching website.layout at once.
HEADER_DISABLE = [
    'website.template_header_default',
    'website.template_header_hamburger',
    'website.template_header_boxed',
    'website.header_navbar_pills_style',
    'website.template_header_stretch',
    'website.template_header_vertical',
    'website.template_header_search',
    'website.template_header_sales_one',
    'website.template_header_sales_two',
    'website.template_header_sales_three',
    'website.template_header_sales_four',
    'website.template_header_sidebar',
    'website.no_autohide_menu',
]
FOOTER_DISABLE = [
    'website.footer_custom',
    'website.template_footer_descriptive',
    'website.template_footer_centered',
    'website.template_footer_links',
    'website.template_footer_minimalist',
    'website.template_footer_contact',
    'website.template_footer_call_to_action',
    'website.template_footer_headline',
]

# Where o-website-value() reads its overrides from. Core only branches on
# specific built-in values ('hamburger', 'sidebar', ...) so 'rhema' matches none
# of them, which is the point: it keeps the default-template rules from applying
# while the Rhema styling comes from its own classes in rm_website.scss. It also
# makes the builder show Rhema as the selected option.
USER_VALUES_SCSS = '/website/static/src/scss/options/user_values.scss'
SCSS_VALUES = {'header-template': "'rhema'", 'footer-template': "'rhema'"}


def _customize_views(env, website, enable, disable):
    """Flip view active flags the way /website/theme_customize_data does.

    Resolution is by ``key`` with ``filter_duplicate()`` and the website domain,
    so a website-specific copy-on-write variant is preferred over the generic
    view, and ``website_id`` in the context makes the write itself COW-aware.
    """
    View = env['ir.ui.view'].with_context(active_test=False, website_id=website.id)

    def resolve(keys):
        domain = expression.AND([[('key', 'in', keys)], website.website_domain()])
        return View.search(domain).filter_duplicate()

    resolve(disable).filtered('active').write({'active': False})
    resolve(enable).filtered(lambda v: not v.active).write({'active': True})


def apply_rhema_layout(env, websites=None):
    """Select the Rhema header and footer on every website.

    Called from post_init_hook, and callable on its own to apply the same
    selection to a database where this module is already installed (the hook
    only runs on a fresh install).
    """
    websites = websites or env['website'].search([])
    if not websites:
        _logger.warning("No website record; Rhema header/footer not selected.")
        return

    Assets = env['web_editor.assets']
    for website in websites:
        _customize_views(env, website, HEADER_ENABLE, HEADER_DISABLE)
        _customize_views(env, website, FOOTER_ENABLE, FOOTER_DISABLE)
        Assets.with_context(website_id=website.id).make_scss_customization(
            USER_VALUES_SCSS, dict(SCSS_VALUES),
        )
        _logger.info("Rhema header and footer selected on website %r.", website.name)


def post_init_hook(env):
    """Make the branded shell the default instead of a box to remember to tick.

    The templates are declared active="False" so they stay selectable variants
    in the builder rather than fighting Odoo's own. Installing the module only
    registers them; something has to select them, and leaving that to a manual
    step means every new database comes up with the stock Odoo layout.

    Runs on install only, so a later deliberate switch in the builder is never
    undone by an upgrade.
    """
    apply_rhema_layout(env)
