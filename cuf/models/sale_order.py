from odoo import models, fields, api


class SaleOrder(models.Model):
    _inherit = 'sale.order'
    proprietaire_id = fields.Many2one(
        'installation.base',
        string="Propriétaire",
        tracking=True,
        help="Sélectionnez un propriétaire depuis la base d'installations"
    )

    @api.onchange('proprietaire_id')
    def onchange_proprietaire(self):
        """
        Copie le texte du propriétaire dans le champ client
        """
        if self.proprietaire_id and self.proprietaire_id.prop:
            prop_text = self.proprietaire_id.prop

            if prop_text:
                partner = self.env['res.partner'].search([
                    ('name', 'ilike', prop_text.strip())
                ], limit=1)

                if partner:
                    self.partner_id = partner
                else:
                    new_partner = self.env['res.partner'].create({
                        'name': prop_text.strip(),
                        'company_type': 'person',
                    })
                    self.partner_id = new_partner

    def _create_invoices(self, grouped=False, final=False, date=None):
        """Surcharge pour lier les installations à la facture créée"""
        moves = super()._create_invoices(grouped=grouped, final=final, date=date)

        for order in self:
            # Récupérer toutes les installations liées à cette commande
            installations = self.env['installation.details'].search([
                ('sale_order_id', '=', order.id)
            ])

            if not installations:
                continue

            # Pour chaque facture créée
            for move in moves:
                # Vérifier si cette facture appartient à cette commande
                # en parcourant les lignes de facture
                for line in move.invoice_line_ids:
                    if line.sale_line_ids and line.sale_line_ids.order_id.id == order.id:
                        # Lier toutes les installations à cette facture
                        installations.write({'move_id': move.id})
                        installations.filtered(lambda i: i.state == 'draft').write({'state': 'facture'})
                        # installation_id dépend de invoice_line_ids, qui ne change
                        # plus à ce stade : on force le recompute pour ne pas
                        # attendre un trigger externe.
                        move._compute_installation_id()
                        break  # Sortir de la boucle une fois la facture trouvée

        return moves

    def action_open_wizard(self):
        """Open the wizard form"""
        return {
            'name': 'Sale Order Wizard',
            'type': 'ir.actions.act_window',
            'res_model': 'sale.custom.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_sale_order_id': self.id,
                'default_partner_id': self.partner_id.id,
            },
        }

    def action_open_base_panneau(self):
        self.ensure_one()

        return {
            'type': 'ir.actions.act_window',
            'name': 'Base Panneau',
            'res_model': 'installation.base',
            'view_mode': 'tree,form',
            'views': [
                (self.env.ref('cuf.view_installation_base_tree').id, 'tree'),
                (False, 'form')
            ],
            'search_view_id': self.env.ref('cuf.view_installation_base_search').id,
            'target': 'current',
            'context': {
                'create': False,
                'active_sale_order_id': self.id,
            }
        }