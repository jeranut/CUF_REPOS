from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError

# -----------------------------
# Lignes de détail d'installation
# -----------------------------
class InstallationDetailLine(models.Model):
    _name = 'installation.detail.line'
    _description = "Ligne de détail d'installation"

    installation_id = fields.Many2one(
        'installation.details',
        string='Installation',
        required=True,
        ondelete='cascade'
    )
    longueur = fields.Float(
        string='Longueur (m)',
        required=True,
        default=1.0
    )
    largeur = fields.Float(
        string='Largeur (m)',
        required=True,
        default=1.0
    )
    surface = fields.Float(
        string='Surface (m²)',
        compute='_compute_surface',
        store=True,
        readonly=True
    )

    @api.depends('longueur', 'largeur')
    def _compute_surface(self):
        for line in self:
            line.surface = line.longueur * line.largeur

    @api.constrains('longueur', 'largeur')
    def _check_dimensions(self):
        for line in self:
            if line.longueur <= 0:
                raise ValidationError(_("La longueur doit être supérieure à 0"))
            if line.largeur <= 0:
                raise ValidationError(_("La largeur doit être supérieure à 0"))


# -----------------------------
# Détails d'installation
# -----------------------------
class InstallationDetails(models.Model):
    _name = 'installation.details'
    _description = "Détails d'installation des panneaux"
    _rec_name = 'reference'

    reference = fields.Char(
        string='Référence',
        readonly=True,
        default=lambda self: _('Nouveau'),
        copy=False
    )
    sale_order_id = fields.Many2one('sale.order', string='Commande associée', required=True)
    sale_order_line_id = fields.Many2one('sale.order.line', string='Ligne de commande', required=True)
    partner_id = fields.Many2one('res.partner', string='Propriétaire', related='sale_order_id.partner_id', readonly=True, store=True)

    # Fiche de la Base des installations à l'origine de cet enregistrement
    # (non renseigné pour les installations créées avant l'ajout de ce champ).
    installation_base_id = fields.Many2one(
        'installation.base',
        string="Fiche Base d'origine",
        readonly=True,
    )

    # Champ pour relier à la facture
    move_id = fields.Many2one('account.move', string='Facture liée', readonly=True)
    move_name = fields.Char(related='move_id.name', string='N° Facture', store=True, readonly=True)
    currency_id = fields.Many2one(related='move_id.currency_id', store=True, readonly=True)
    amount_total_signed = fields.Monetary(
        related='move_id.amount_total_signed',
        string='Montant facture (signé)',
        currency_field='currency_id',
        store=True,
        readonly=True,
    )

    # Localisation
    fokontany = fields.Char(string='Fokontany (ancien, texte libre)', required=True)
    fokontany_id = fields.Many2one('cuf.fokontany', string='Fokontany')
    quartier = fields.Char(string='Quartier', required=True)
    secteur = fields.Char(string='Secteur', required=True)
    proximite = fields.Char(string='Proximité')
    latitude = fields.Float(string='Latitude', digits=(10, 6))
    longitude = fields.Float(string='Longitude', digits=(10, 6))

    # Lignes panneaux
    line_ids = fields.One2many('installation.detail.line', 'installation_id', string='Lignes de panneau')
    total_surface = fields.Float(string='Surface totale (m²)', compute='_compute_total_surface', store=True, readonly=True)

    @api.depends('line_ids.surface')
    def _compute_total_surface(self):
        for record in self:
            record.total_surface = sum(record.line_ids.mapped('surface'))

    # Caractéristiques techniques
    product_id = fields.Many2one('product.product', string='Type de panneau', required=True)
    nature = fields.Selection([('bois','Bois'),('beton','Béton'),('metalique','Métallique')], default='metalique', required=True)
    support = fields.Selection([('poteau','Poteau'),('facade','Façade'),('mur','Mur'),('totem','Totem'),('abribus','Abribus'),('autre','Autre')], default='poteau', required=True)
    orientation_route = fields.Selection([('perpendiculaire','Perpendiculaire'),('parallele','Parallèle')], default='perpendiculaire', required=True)
    hauteur_sol = fields.Float(string='Hauteur par rapport au sol (m)', default=3.0, required=True)
    contenu_affiche = fields.Selection([('marque','Marque'),('annonceur','Annonceur')], default='marque', required=True)
    type_contenu = fields.Selection([('commercial','Commercial'),('institutionnel','Institutionnel')], default='commercial', required=True)
    periodicite = fields.Selection([('temporaire','Temporaire'),('permanent','Permanent')], default='permanent', required=True)
    etat_general = fields.Selection([('bon','Bon'),('moyen','Moyen'),('degrade','Dégradé')], default='bon', required=True)
    conformite = fields.Selection([('conforme','Conforme'),('non_conforme','Non conforme')], default='conforme', required=True)
    autorisation = fields.Selection([('Oui','Oui'),('Non','Non')])
    numero_permis = fields.Char(string='Numéro de permis')
    date_installation = fields.Date(string="Date d'installation", default=fields.Date.today, required=True)
    observation = fields.Text(string='Observations complémentaires')
    prop = fields.Text(string='prop')

    # State workflow
    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('facture', 'Facturé'),
        ('regularise', 'Regularisé'),
        ('cancelled', 'Annulé'),
    ], default='draft', required=True)

    _sql_constraints = [('hauteur_positive','CHECK(hauteur_sol >= 0)','La hauteur ne peut pas être négative')]

    @api.model
    def create(self, vals):
        if vals.get('reference', _('Nouveau')) == _('Nouveau'):
            vals['reference'] = self.env['ir.sequence'].next_by_code('installation.details') or _('Nouveau')
        return super().create(vals)

    @api.constrains('latitude','longitude')
    def _check_coordinates(self):
        for record in self:
            if record.latitude and not (-90 <= record.latitude <= 90):
                raise ValidationError(_("La latitude doit être entre -90 et 90 degrés"))
            if record.longitude and not (-180 <= record.longitude <= 180):
                raise ValidationError(_("La longitude doit être entre -180 et 180 degrés"))

    def action_regularise(self):
        """Passe les installations de 'facture' (cas normal) ou 'draft'
        (rétrocompatibilité si un paiement intervient avant la liaison
        move_id) à 'regularise'."""
        to_regularise = self.filtered(lambda r: r.state in ('draft', 'facture'))
        if to_regularise:
            to_regularise.write({'state': 'regularise'})
        return True

    def action_cancel(self):
        self.filtered(lambda r: r.state != 'cancelled').write({'state': 'cancelled'})

    def action_reset_to_draft(self):
        self.filtered(lambda r: r.state == 'cancelled').write({'state': 'draft'})

    def action_view_invoice(self):
        """Ouvre la facture liée (bouton intelligent du formulaire)."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'res_id': self.move_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def name_get(self):
        result = []
        for record in self:
            name = f"[{record.reference}]"
            if record.partner_id:
                name += f" - {record.partner_id.name}"
            if record.product_id:
                name += f" - {record.product_id.name}"
            result.append((record.id, name))
        return result