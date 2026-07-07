# -*- coding: utf-8 -*-

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    cuf_google_maps_api_key = fields.Char(
        string="Clé API Google Maps",
        config_parameter='cuf.google_maps_api_key',
        help="Clé API Google Maps utilisée pour afficher la vue satellite "
             "(Google Earth) des installations.",
    )
    cuf_report_header_image = fields.Binary(
        string="Image d'en-tête des avis",
        attachment=False,
        help="Image affichée en haut des avis de paiement. Si elle n'est pas "
             "renseignée, l'image statique du module est utilisée.",
    )
    cuf_arrete_tarifaire = fields.Char(
        string="Arrêté tarifaire",
        config_parameter='cuf.arrete_tarifaire',
        default="N° 99-CUF/CAB.2025 du 25 Août 2025",
        help="Référence de l'arrêté affichée dans les avis de paiement.",
    )

    def get_values(self):
        res = super().get_values()
        res.update(
            cuf_report_header_image=self.env['ir.config_parameter'].sudo().get_param(
                'cuf.report_header_image'
            )
        )
        return res

    def set_values(self):
        super().set_values()
        self.env['ir.config_parameter'].sudo().set_param(
            'cuf.report_header_image',
            self.cuf_report_header_image or '',
        )
