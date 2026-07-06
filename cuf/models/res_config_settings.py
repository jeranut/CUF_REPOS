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
