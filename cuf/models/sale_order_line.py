# sale_order_line.py
from odoo import models, fields

class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    installation_ids = fields.One2many(
        'installation.details',
        'sale_order_line_id',
        string='Détails d\'installation'
    )