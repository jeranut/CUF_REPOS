# -*- coding: utf-8 -*-

from odoo import fields, models


class CufFokontany(models.Model):
    _name = 'cuf.fokontany'
    _description = 'Fokontany (Commune Urbaine de Fianarantsoa)'
    _order = 'name'

    name = fields.Char(string='Fokontany', required=True)

    _sql_constraints = [
        ('name_uniq', 'UNIQUE(name)', 'Ce fokontany existe déjà.'),
    ]
