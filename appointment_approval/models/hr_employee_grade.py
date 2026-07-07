# -*- coding: utf-8 -*-
from odoo import fields, models


class HrEmployeeGrade(models.Model):
    _name = "hr.employee.grade"
    _description = "Grade"
    _order = "sequence, name"

    name = fields.Char(required=True)
    sequence = fields.Integer(default=10)

    _sql_constraints = [
        ("name_uniq", "UNIQUE(name)", "Ce grade existe déjà."),
    ]
