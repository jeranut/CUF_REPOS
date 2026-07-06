# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class AvisDistributionWizard(models.TransientModel):
    _name = 'avis.distribution.wizard'
    _description = "Générer une tournée de distribution d'avis de paiement"

    agent_id = fields.Many2one(
        'res.users',
        string="Agent de recouvrement",
        required=True,
    )
    date_tournee = fields.Date(
        string="Date prévue",
        default=fields.Date.today,
        required=True,
    )
    secteur = fields.Char(string="Secteur/Zone")
    fokontany_id = fields.Many2one('cuf.fokontany', string="Fokontany")
    move_ids = fields.Many2many(
        'account.move',
        string="Factures à inclure",
        domain=[
            ('move_type', '=', 'out_invoice'),
            ('state', '=', 'posted'),
            ('installation_id', '!=', False),
            ('installation_id.latitude', '!=', 0),
            ('installation_id.longitude', '!=', 0),
            ('distribution_line_id', '=', False),
        ],
        help="Sélection manuelle de factures (l'avis de paiement est généré "
             "automatiquement pour celles qui ne l'ont pas encore). Si "
             "renseigné, les filtres Secteur/Fokontany ci-dessous sont "
             "ignorés et la détection automatique n'est pas utilisée.",
    )

    def _base_domain(self):
        domain = [
            ('move_type', '=', 'out_invoice'),
            ('state', '=', 'posted'),
        ]
        if self.secteur:
            domain.append(('installation_id.secteur', '=', self.secteur))
        if self.fokontany_id:
            domain.append(('installation_id.fokontany_id', '=', self.fokontany_id.id))
        return domain

    def _get_moves_domain(self):
        return self._base_domain() + [
            ('avis_paiement_genere', '=', True),
            ('installation_id', '!=', False),
            ('installation_id.latitude', '!=', 0),
            ('installation_id.longitude', '!=', 0),
            ('distribution_line_id', '=', False),
        ]

    def _get_no_moves_message(self):
        """Diagnostic différencié : identifie le premier critère qui, une
        fois appliqué, ne laisse plus aucune facture — plutôt qu'un message
        générique unique."""
        Move = self.env['account.move']
        base = self._base_domain()
        steps = [
            (base + [('avis_paiement_genere', '=', True)],
             _("Aucune facture avec un avis de paiement déjà généré pour ces critères.")),
        ]
        steps.append((
            steps[-1][0] + [('installation_id', '!=', False)],
            _("Des avis de paiement existent pour ces critères, mais aucune facture n'a d'installation liée."),
        ))
        steps.append((
            steps[-1][0] + [('installation_id.latitude', '!=', 0), ('installation_id.longitude', '!=', 0)],
            _("Des factures éligibles existent, mais aucune n'a de coordonnées valides (latitude/longitude)."),
        ))
        steps.append((
            steps[-1][0] + [('distribution_line_id', '=', False)],
            _("Toutes les factures éligibles avec coordonnées sont déjà planifiées dans une tournée."),
        ))

        for domain, message in steps:
            if not Move.search_count(domain):
                return message
        return _("Aucun avis de paiement éligible trouvé pour ces critères.")

    def action_generer_tournee(self):
        self.ensure_one()
        if self.move_ids:
            moves = self.move_ids
        else:
            moves = self.env['account.move'].search(self._get_moves_domain())
            if not moves:
                raise UserError(self._get_no_moves_message())

        # Sélection manuelle ou automatique : les factures qui n'ont pas
        # encore leur avis de paiement généré le reçoivent maintenant, pour
        # éviter le clic facture par facture sur « AVIS DE PAYMENT ».
        moves._mark_avis_paiement_genere()

        # Tri simple alphabétique secteur puis quartier — pas d'algorithme
        # d'optimisation d'itinéraire pour cette version.
        moves = moves.sorted(key=lambda m: (
            m.installation_id.secteur or '',
            m.installation_id.quartier or '',
        ))

        tournee = self.env['avis.distribution.tournee'].create({
            'agent_id': self.agent_id.id,
            'date_tournee': self.date_tournee,
            'secteur': self.secteur,
        })

        sequence = 10
        for move in moves:
            self.env['avis.distribution.ligne'].create({
                'tournee_id': tournee.id,
                'move_id': move.id,
                'sequence': sequence,
            })
            sequence += 10

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'avis.distribution.tournee',
            'res_id': tournee.id,
            'view_mode': 'form',
            'target': 'current',
        }
