from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

from ..utils.mapping import normalize_nature, normalize_support


class SaleBaseWizard(models.TransientModel):
    _name = 'sale.base.wizard'
    _description = "Wizard pour créer une installation à partir de la base"

    # =========================
    # CHAMPS PRINCIPAUX
    # =========================

    sale_order_id = fields.Many2one(
        'sale.order',
        string='Commande'
    )

    partner_name = fields.Char(
        string="Propriétaire",
        readonly=True
    )

    product_id = fields.Many2one(
        'product.product',
        string="Type de panneau",
        domain="[('name', 'ilike', 'panneau')]",
        required=True
    )

    date_installation = fields.Date(
        string="Date d'installation",
        required=True,
        default=fields.Date.today
    )

    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('done', 'Fait'),
        ('cancel', 'Annulé')
    ], default='draft', readonly=True)

    # =========================
    # DIMENSIONS
    # =========================

    longueur = fields.Float(string="Longueur (m)", required=True, default=1.0)
    largeur = fields.Float(string="Largeur (m)", required=True, default=1.0)

    surface = fields.Float(
        string="Surface (m²)",
        compute="_compute_surface",
        store=True,
        readonly=True
    )

    # =========================
    # LOCALISATION
    # =========================

    fokontany = fields.Char(string="Fokontany (ancien, texte libre)")
    fokontany_id = fields.Many2one('cuf.fokontany', string="Fokontany")
    quartier = fields.Char(string="Quartier", required=True)
    secteur = fields.Char(string="Secteur", required=True)
    proximite = fields.Char(string="Proximité")

    latitude = fields.Float(string="Latitude", digits=(10, 6))
    longitude = fields.Float(string="Longitude", digits=(10, 6))

    # =========================
    # CARACTÉRISTIQUES
    # =========================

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
    ], default='perpendiculaire')

    hauteur_sol = fields.Float(string="Hauteur sol (m)", default=3.0)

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

    etat_general = fields.Selection([
        ('bon', 'Bon'),
        ('moyen', 'Moyen'),
        ('degrade', 'Dégradé')
    ], default='bon')

    conformite = fields.Selection([
        ('conforme', 'Conforme'),
        ('non_conforme', 'Non conforme')
    ], default='conforme')

    numero_permis = fields.Char(string="Numéro de permis")
    observation = fields.Text(string="Observations")

    # =========================
    # COMPUTE
    # =========================

    @api.depends('longueur', 'largeur')
    def _compute_surface(self):
        for rec in self:
            rec.surface = rec.longueur * rec.largeur

    # =========================
    # CONTRAINTES
    # =========================

    @api.constrains('longueur', 'largeur')
    def _check_dimensions(self):
        for rec in self:
            if rec.longueur <= 0 or rec.largeur <= 0:
                raise ValidationError(_("Les dimensions doivent être positives."))

    # =========================
    # DEFAULT GET
    # =========================
    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)

        base_id = self.env.context.get('active_id')
        if base_id:
            base = self.env['installation.base'].browse(base_id)

            # =========================
            # MAPPINGS POUR LES SELECTION
            # =========================
            import unicodedata

            def map_selection(value, mapping, default):
                """Normalise la valeur et la convertit selon le mapping"""
                if not value:
                    return default
                normalized = unicodedata.normalize('NFKD', value).encode('ascii', 'ignore').decode().lower().strip()
                return mapping.get(normalized, default)

            orientation_map = {
                'perpendiculaire': 'perpendiculaire',
                'parallele': 'parallele',
                'parallèle': 'parallele',
            }

            contenu_map = {
                'marque': 'marque',
                'annonceur': 'annonceur',
            }

            type_contenu_map = {
                'commercial': 'commercial',
                'institutionnel': 'institutionnel',
            }

            periodicite_map = {
                'temporaire': 'temporaire',
                'permanent': 'permanent',
            }

            etat_map = {
                'bon': 'bon',
                'moyen': 'moyen',
                'degrade': 'degrade',
                'dégradé': 'degrade',
            }

            conformite_map = {
                'conforme': 'conforme',
                'non conforme': 'non_conforme',
            }

            # =========================
            # MISE A JOUR DES CHAMPS
            # =========================
            res.update({
                'partner_name': base.prop,
                'product_id': base.product_id.id if base.product_id else False,
                'date_installation': base.date_installation or fields.Date.today(),
                'longueur': base.longueur,
                'largeur': base.largeur,
                'surface': base.surface,
                'fokontany': base.fokontany,
                'fokontany_id': base.fokontany_id.id if base.fokontany_id else False,
                'quartier': base.quartier or base.fokontany,
                'secteur': base.secteur,
                'proximite': base.proximite,
                'latitude': base.latitude,
                'longitude': base.longitude,
                # mapping mutualisé avec installation_base.py (cuf/utils/mapping.py)
                'nature': normalize_nature(base.nature),
                'support': normalize_support(base.support),
                'orientation_route': map_selection(base.orientation_route, orientation_map, 'perpendiculaire'),
                'hauteur_sol': base.hauteur_sol,
                'contenu_affiche': map_selection(base.contenu_affiche, contenu_map, 'marque'),
                'type_contenu': map_selection(base.type_contenu, type_contenu_map, 'commercial'),
                'periodicite': map_selection(base.periodicite, periodicite_map, 'permanent'),
                'etat_general': map_selection(base.etat_general, etat_map, 'bon'),
                'conformite': map_selection(base.conformite, conformite_map, 'conforme'),
                'numero_permis': base.numero_permis,
                'observation': base.observation,
            })

        return res

    # =========================
    # ACTION VALIDATE
    # =========================

    def action_validate(self):
        self.ensure_one()

        if not self.partner_name:
            raise ValidationError(_("Le propriétaire est obligatoire."))

        fokontany_name = self.fokontany or self.fokontany_id.name
        missing_fields = []
        if not fokontany_name:
            missing_fields.append(_("Fokontany"))
        if not self.quartier:
            missing_fields.append(_("Quartier"))
        if not self.secteur:
            missing_fields.append(_("Secteur"))
        if missing_fields:
            raise ValidationError(
                _("Veuillez renseigner les champs obligatoires suivants : %s.")
                % ", ".join(missing_fields)
            )

        Partner = self.env['res.partner']
        SaleOrder = self.env['sale.order']

        # 🔎 Rechercher ou créer client
        partner = Partner.search([('name', '=', self.partner_name)], limit=1)
        if not partner:
            partner = Partner.create({
                'name': self.partner_name,
                'customer_rank': 1,
            })

        # 🧾 Créer devis
        sale_order = SaleOrder.create({
            'partner_id': partner.id,
        })

        # 📦 Créer ligne de vente
        order_line = self.env['sale.order.line'].create({
            'order_id': sale_order.id,
            'product_id': self.product_id.id,
            'product_uom_qty': self.surface,
            'price_unit': self.product_id.list_price,
            'product_uom': self.product_id.uom_id.id,
            'name': f"Panneau {self.longueur} x {self.largeur} = {self.surface} m²",
        })

        # 🏗️ Créer installation.details
        base_id = self.env.context.get('active_id')
        self.env['installation.details'].create({
            'sale_order_id': sale_order.id,
            'sale_order_line_id': order_line.id,
            'installation_base_id': base_id,
            'product_id': self.product_id.id,
            'fokontany': fokontany_name,
            'fokontany_id': self.fokontany_id.id if self.fokontany_id else False,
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
            'line_ids': [(0, 0, {
                'longueur': self.longueur,
                'largeur': self.largeur,
            })],
        })

        self.state = 'done'
        if base_id:
            base = self.env['installation.base'].browse(base_id)
            base.state = 'done'

        sale_order.message_post(
            body="✅ Devis et installation créés automatiquement à partir de la base."
        )

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'res_id': sale_order.id,
            'view_mode': 'form',
            'target': 'current',
        }

    # =========================
    # ACTION CANCEL
    # =========================

    def action_cancel(self):
        self.state = 'cancel'
        return {'type': 'ir.actions.act_window_close'}
