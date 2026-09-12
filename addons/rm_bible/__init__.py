from . import controllers
from . import models


def post_init_hook(env):
    """Load the shipped Bibles once the version records exist."""
    env['rm.bible.version'].search([]).action_load_corpus()
