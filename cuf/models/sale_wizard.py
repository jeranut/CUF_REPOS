from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class SaleCustomWizard(models.TransientModel):
    _name = 'sale.custom.wizard'
    _description = 'Wizard pour les détails d\'installation des panneaux'

    # SECTION 1: INFORMATIONS DE BASE
    sale_order_id = fields.Many2one(
        'sale.order',
        string='Commande',
        required=True
    )
    partner_id = fields.Many2one(
        'res.partner',
        string='Client/Propriétaire',
        readonly=True
    )

    product_id = fields.Many2one(
        'product.product',
        string='Type de panneau',
        domain="[('name', 'ilike', 'panneau')]",
        required=True
    )

    date_installation = fields.Date(
        string='Date d\'installation',
        default=fields.Date.today,
        required=True
    )

    # SECTION 2: DIMENSIONS (wizard uniquement)
    longueur = fields.Float(string='Longueur (m)', required=True, default=1.0)
    largeur = fields.Float(string='Largeur (m)', required=True, default=1.0)

    surface = fields.Float(
        string='Surface calculée (m²)',
        compute='_compute_surface',
        store=True,
        readonly=True
    )

    # SECTION 3: LOCALISATION
    fokontany = fields.Char(string='Fokontany', required=True)
    quartier = fields.Char(string='Quartier', required=True)
    secteur = fields.Char(string='Secteur', required=True)
    proximite = fields.Char(string='Proximité')
    latitude = fields.Float(string='Latitude', digits=(10, 6))
    longitude = fields.Float(string='Longitude', digits=(10, 6))

    # SECTION 4: CARACTÉRISTIQUES (wizard uniquement)
    nature = fields.Selection([
        ('bois', 'Bois'),
        ('beton', 'Béton'),
        ('metalique', 'Métalique'),

    ], string='Nature', required=True, default='metalique')

    support = fields.Selection([
        ('poteau', 'Poteau'),
        ('facade', 'Façade'),
        ('mur', 'Mur'),
        ('totem', 'Totem'),
        ('abribus', 'Abribus'),
        ('autre', 'Autre')
    ], default='poteau', required=True)

    orientation_route = fields.Selection([
        ('perpendiculaire', 'Perpendiculaire'),
        ('parallele', 'Parallèle')
    ], default='perpendiculaire', required=True)

    hauteur_sol = fields.Float(string='Hauteur sol (m)', default=3.0)

    # SECTION 5: CONTENU
    contenu_affiche = fields.Selection([
        ('marque', 'Marque'),
        ('annonceur', 'Annonceur')
    ], default='marque')

    type_contenu = fields.Selection([
        ('commercial', 'Commercial'),
        ('institutionnel', 'Institutionnel')
    ], default='commercial')

    periodicite = fields.Selection([
        ('temporaire', 'Temporaire'),
        ('permanent', 'Permanent')
    ], default='permanent')

    # SECTION 6
    etat_general = fields.Selection([
        ('bon', 'Bon'),
        ('moyen', 'Moyen'),
        ('degrade', 'Dégradé')
    ], default='bon')

    conformite = fields.Selection([
        ('conforme', 'Conforme'),
        ('non_conforme', 'Non conforme')
    ], default='conforme')

    numero_permis = fields.Char(string='Numéro de permis')
    observation = fields.Text(string='Observations')

    # ================= COMPUTE =================
    @api.depends('longueur', 'largeur')
    def _compute_surface(self):
        for rec in self:
            rec.surface = rec.longueur * rec.largeur

    @api.constrains('longueur', 'largeur')
    def _check_values(self):
        for rec in self:
            if rec.longueur <= 0 or rec.largeur <= 0:
                raise ValidationError(_("Les dimensions doivent être positives"))

    # ================= DEFAULT =================
    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if self.env.context.get('active_id'):
            order = self.env['sale.order'].browse(self.env.context['active_id'])
            res.update({
                'sale_order_id': order.id,
                'partner_id': order.partner_id.id,
            })
        return res

    # ================= ACTION =================
    # ================= ACTION =================
    def action_validate(self):
        self.ensure_one()

        surface_calculee = self.surface

        # Ligne de vente
        order_line = self.env['sale.order.line'].create({
            'order_id': self.sale_order_id.id,
            'product_id': self.product_id.id,
            'product_uom_qty': surface_calculee,
            'price_unit': self.product_id.list_price,
            'product_uom': self.product_id.uom_id.id,
            'name': f"Panneau {self.longueur} x {self.largeur} = {surface_calculee} m²",
        })

        # ✅ CRÉER UNE LIGNE DANS installation.detail.line
        line_vals = {
            'longueur': self.longueur,
            'largeur': self.largeur,
            # surface sera calculée automatiquement par _compute_surface
        }

        # ✅ CRÉER L'INSTALLATION AVEC line_ids
        installation_vals = {
            'sale_order_id': self.sale_order_id.id,
            'sale_order_line_id': order_line.id,
            'product_id': self.product_id.id,
            'fokontany': self.fokontany,
            'quartier': self.quartier,
            'secteur': self.secteur,
            'proximite': self.proximite,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'date_installation': self.date_installation,
            'observation': self.observation,
            'nature': self.nature,
            'support': self.support,
            'orientation_route': self.orientation_route,
            'hauteur_sol': self.hauteur_sol,
            'contenu_affiche': self.contenu_affiche,
            'type_contenu': self.type_contenu,
            'periodicite': self.periodicite,
            'etat_general': self.etat_general,
            'conformite': self.conformite,
            'numero_permis': self.numero_permis,
            # ✅ AJOUTER LES LIGNES DE DIMENSIONS
            'line_ids': [(0, 0, line_vals)],
        }

        installation = self.env['installation.details'].create(installation_vals)

        self.sale_order_id.message_post(
            body=f"✅ Installation créée — Réf : {getattr(installation, 'reference', '')}"
        )

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'res_id': self.sale_order_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_cancel(self):
        return {'type': 'ir.actions.act_window_close'}
