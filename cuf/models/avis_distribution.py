# -*- coding: utf-8 -*-

import logging

from odoo import models, fields, api, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

# Fourchette approximative des coordonnées de Madagascar (WGS84, [lat, lng]),
# utilisée pour détecter une inversion latitude/longitude — piège fréquent
# avec Leaflet, qui attend [lat, lng] alors que GeoJSON utilise [lng, lat].
MADAGASCAR_LAT_RANGE = (-26, -11)
MADAGASCAR_LNG_RANGE = (43, 51)


class AvisDistributionTournee(models.Model):
    _name = 'avis.distribution.tournee'
    _description = "Tournée de distribution des avis de paiement"
    _order = 'date_tournee desc, id desc'

    name = fields.Char(
        string="Référence",
        readonly=True,
        copy=False,
        default=lambda self: _('Nouveau'),
    )
    agent_id = fields.Many2one(
        'res.users',
        string="Agent de recouvrement",
        required=True,
    )
    date_tournee = fields.Date(
        string="Date prévue",
        required=True,
        default=fields.Date.today,
    )
    secteur = fields.Char(string="Secteur/Zone")
    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('in_progress', 'En cours'),
        ('done', 'Terminée'),
        ('cancelled', 'Annulée'),
    ], default='draft', required=True)
    ligne_ids = fields.One2many(
        'avis.distribution.ligne', 'tournee_id',
        string="Avis à distribuer",
    )
    taux_distribution = fields.Float(
        string="Taux de distribution (%)",
        compute='_compute_taux_distribution',
        store=True,
    )

    @api.depends('ligne_ids.state')
    def _compute_taux_distribution(self):
        for tournee in self:
            total = len(tournee.ligne_ids)
            if not total:
                tournee.taux_distribution = 0.0
                continue
            distribues = len(tournee.ligne_ids.filtered(lambda l: l.state == 'distribue'))
            tournee.taux_distribution = (distribues / total) * 100

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('Nouveau')) == _('Nouveau'):
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'avis.distribution.tournee'
                ) or _('Nouveau')
        return super().create(vals_list)


class AvisDistributionLigne(models.Model):
    _name = 'avis.distribution.ligne'
    _description = "Avis de paiement à distribuer (point de tournée)"
    _order = 'sequence, id'

    tournee_id = fields.Many2one(
        'avis.distribution.tournee',
        string="Tournée",
        required=True,
        ondelete='cascade',
    )
    agent_id = fields.Many2one(
        'res.users',
        string="Agent de recouvrement",
        related='tournee_id.agent_id',
        store=True,
        readonly=True,
    )
    move_id = fields.Many2one(
        'account.move',
        string="Avis de paiement",
        required=True,
    )
    installation_id = fields.Many2one(
        'installation.details',
        string="Installation",
        related='move_id.installation_id',
        store=True,
        readonly=True,
    )
    # [lat, lng] — ordre Leaflet/Google Maps, jamais l'ordre GeoJSON [lng, lat].
    latitude = fields.Float(
        related='installation_id.latitude',
        store=True,
        digits=(10, 6),
        readonly=True,
    )
    longitude = fields.Float(
        related='installation_id.longitude',
        store=True,
        digits=(10, 6),
        readonly=True,
    )
    partner_id = fields.Many2one(
        'res.partner',
        related='move_id.partner_id',
        store=True,
        readonly=True,
    )
    fokontany = fields.Many2one(
        'cuf.fokontany',
        string="Fokontany",
        related='installation_id.fokontany_id',
        store=True,
        readonly=True,
    )
    quartier = fields.Char(related='installation_id.quartier', store=True, readonly=True)
    secteur = fields.Char(related='installation_id.secteur', store=True, readonly=True)
    currency_id = fields.Many2one(
        'res.currency',
        related='move_id.currency_id',
        store=True,
        readonly=True,
    )
    amount_total = fields.Monetary(
        string="Montant",
        related='move_id.amount_total',
        store=True,
        readonly=True,
        currency_field='currency_id',
    )

    sequence = fields.Integer(string="Ordre de passage", default=10)
    state = fields.Selection([
        ('a_distribuer', 'À distribuer'),
        ('distribue', 'Distribué'),
        ('absent', 'Absent'),
        ('refuse', 'Refusé'),
    ], default='a_distribuer', required=True)
    date_distribution = fields.Datetime(string="Date de distribution", readonly=True)
    preuve = fields.Binary(string="Photo de remise", attachment=True)
    commentaire = fields.Text(string="Commentaire agent")

    # Coordonnées hors fourchette Madagascar (probable inversion lat/lng) :
    # on n'empêche pas l'enregistrement (le géocodage amont peut être corrigé
    # plus tard), on exclut simplement la ligne de l'affichage carte et on
    # l'indique par un badge dans la vue kanban.
    coordonnees_suspectes = fields.Boolean(
        string="Coordonnées suspectes",
        compute='_compute_coordonnees_suspectes',
        store=True,
    )

    @api.depends('latitude', 'longitude')
    def _compute_coordonnees_suspectes(self):
        for line in self:
            line.coordonnees_suspectes = not line._coordonnees_valides()

    def _coordonnees_valides(self):
        self.ensure_one()
        if not self.latitude and not self.longitude:
            return True
        lat_ok = MADAGASCAR_LAT_RANGE[0] <= self.latitude <= MADAGASCAR_LAT_RANGE[1]
        lng_ok = MADAGASCAR_LNG_RANGE[0] <= self.longitude <= MADAGASCAR_LNG_RANGE[1]
        return lat_ok and lng_ok

    @api.constrains('latitude', 'longitude')
    def _check_coordonnees_madagascar(self):
        for line in self:
            if not line._coordonnees_valides():
                _logger.warning(
                    "Coordonnées suspectes pour %s: possible inversion lat/lng "
                    "(latitude=%s, longitude=%s)",
                    line.installation_id.reference or line.id,
                    line.latitude,
                    line.longitude,
                )

    @api.constrains('move_id')
    def _check_move_unique_distribution(self):
        for line in self:
            existing = line.move_id.distribution_line_id
            if existing and existing != line:
                raise UserError(_(
                    "L'avis de paiement de la facture %(facture)s est déjà "
                    "planifié dans la tournée %(tournee)s.",
                    facture=line.move_id.display_name,
                    tournee=existing.tournee_id.name,
                ))

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        for line in lines:
            line.move_id.distribution_line_id = line.id
        return lines

    def action_marquer_distribue(self):
        self.write({
            'state': 'distribue',
            'date_distribution': fields.Datetime.now(),
        })

    def action_marquer_absent(self):
        self.write({
            'state': 'absent',
            'date_distribution': fields.Datetime.now(),
        })

    def action_marquer_refuse(self):
        self.write({
            'state': 'refuse',
            'date_distribution': fields.Datetime.now(),
        })
