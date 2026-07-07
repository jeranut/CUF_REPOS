# -*- coding: utf-8 -*-
from odoo import fields, models


class HrEmployeeCorps(models.Model):
    _name = "hr.employee.corps"
    _description = "Corps"
    _order = "sequence, name"

    name = fields.Char(required=True)
    sequence = fields.Integer(default=10)

    _sql_constraints = [
        ("name_uniq", "UNIQUE(name)", "Ce corps existe déjà."),
    ]
