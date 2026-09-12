from odoo import models


class IrHttp(models.AbstractModel):
    _inherit = ['ir.http']

    @classmethod
    def _get_translation_frontend_modules_name(cls):
        """Ship this module's JS terms to the frontend.

        Without it the player and the submission form fall back to English on
        the Malagasy and French pages, since /website/translations only serves
        the modules listed here.
        """
        return super()._get_translation_frontend_modules_name() + ['rm_testimonies']
