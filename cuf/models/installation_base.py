from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


# -----------------------------
# Lignes de détail d'installation
# -----------------------------

class InstallationDetails(models.Model):
    _name = 'installation.base'
    _description = 'Détails base'
    _rec_name = 'prop'


    _inherit = ['mail.thread', 'mail.activity.mixin']


    active = fields.Boolean(string='Actif', default=True, tracking=True)
    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('done', 'Fait'),
        ('cancel', 'Annulé')
    ], string='État', default='draft', tracking=True, readonly=True, copy=False)

    # Localisation
    fokontany = fields.Char(string='Fokontany', tracking=True)
    quartier = fields.Char(string='Quartier', tracking=True)
    secteur = fields.Char(string='Secteur', tracking=True)
    proximite = fields.Char(string='Proximité', help="Près de l'école, centre ville, etc.", tracking=True)
    latitude = fields.Float(string='Latitude', digits=(10, 6), tracking=True)
    longitude = fields.Float(string='Longitude', digits=(10, 6), tracking=True)
    product_id = fields.Many2one('product.product', string='Type de panneau', tracking=True)
    nature = fields.Char(string='Nature', tracking=True)
    support = fields.Char(string='Support', tracking=True)
    longueur = fields.Float(string='Longueur (m)', tracking=True)
    largeur = fields.Float(string='Largeur (m)', tracking=True)
    surface = fields.Char(string='Surface (m²)', tracking=True, compute='_compute_surface')
    orientation_route = fields.Selection([
        ('perpendiculaire', 'Perpendiculaire'),
        ('parallele', 'Parallèle')
    ], string='Orientation par rapport à la route', default='perpendiculaire', tracking=True)

    hauteur_sol = fields.Float(string='Hauteur par rapport au sol (m)', default=3.0, tracking=True)

    contenu_affiche = fields.Selection([
        ('marque', 'Marque'),
        ('annonceur', 'Annonceur')
    ], string='Contenu affiché', default='marque', tracking=True)
    type_contenu = fields.Char(string='Type contenu', tracking=True)

    periodicite = fields.Selection([
        ('temporaire', 'Temporaire'),
        ('permanent', 'Permanent')
    ], string='Périodicité', default='permanent', tracking=True)

    etat_general = fields.Selection([
        ('bon', 'Bon'),
        ('moyen', 'Moyen'),
        ('degrade', 'Dégradé')
    ], string='État général', default='bon', tracking=True)
    conformite = fields.Char(string='Conformité', tracking=True)
    autorisation = fields.Selection([
        ('oui', 'Oui'),
        ('non', 'Non')
    ], string='Autorisation', tracking=True)

    numero_permis = fields.Char(string='Numéro de permis', tracking=True)
    date_installation = fields.Date(string='Date d\'installation', tracking=True)
    observation = fields.Text(string='Observations complémentaires', tracking=True)
    prop = fields.Char( string ='Propriétaire', tracking=True)
    partner_id = fields.Many2one('res.partner', string='Client')
    image_url = fields.Char(string="Image mWater")

    image_preview = fields.Html(
        string="Aperçu image",
        compute="_compute_image_preview",
        sanitize=False
    )
    satellite_image = fields.Html(
        string="Vue Google Earth",
        compute="_compute_satellite_image",
        sanitize=False
    )


    @api.depends('longueur', 'largeur')
    def _compute_surface(self):
        for rec in self:
            if rec.longueur and rec.largeur:
                rec.surface = (rec.longueur or 0.0) * (rec.largeur or 0.0)
            else:
                rec.surface = ''

    def action_draft(self):
        """Mettre en brouillon"""
        for record in self:
            record.state = 'draft'
        return True

    def action_done(self):
        """Marquer comme fait"""
        for record in self:
            record.state = 'done'
        return True

    def action_cancel(self):
        """Annuler"""
        for record in self:
            record.state = 'cancel'
        return True

    def action_open_custom_wizard(self):
        return {
            'name': "Détails d'installation - Panneau",
            'type': 'ir.actions.act_window',
            'res_model': 'sale.custom.wizard',
            'view_mode': 'form',
            'view_id': self.env.ref('cuf.view_sale_custom_wizard_form').id,  # ton XML ID du wizard
            'target': 'new',
            'context': {
                'default_proprietaire_name': self.prop,
                'default_product_id': self.product_id.id if self.product_id else False,
                'default_date_installation': self.date_installation,
                'default_longueur': self.longueur,
                'default_largeur': self.largeur,
                'default_surface': self.surface,
            },
        }

    def action_open_base_wizard(self):
        self.ensure_one()

        # Vérification de l'état avant d'ouvrir le wizard
        if self.state == 'done':
            raise UserError(
                _("❌ Cette installation a déjà été traitée. Veuillez la consulter dans les détails des installations."))
        elif self.state == 'cancel':
            raise UserError(_("⚠️ Cette installation est annulée."))

        # Si état = draft, on ouvre le wizard
        return {
            'name': _('Créer une installation'),
            'type': 'ir.actions.act_window',
            'res_model': 'sale.base.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'active_id': self.id,
            }
        }

    @api.depends('latitude', 'longitude')
    def _compute_satellite_image(self):
        for rec in self:
            if rec.latitude and rec.longitude:
                rec.satellite_image = f'''
                        <iframe width="100%" height="400" frameborder="0" style="border:0; border-radius:8px;"
                            src="https://www.google.com/maps/embed/v1/place?key=AIzaSyDXJk_oKaFr7r-o5T9xCGg3DwgQMFymuKM&q={rec.latitude},{rec.longitude}&maptype=satellite"
                            allowfullscreen>
                        </iframe>
                    '''
            else:
                rec.satellite_image = '<div>Pas de coordonnées</div>'

    @api.depends('image_url')
    def _compute_image_preview(self):
        for rec in self:
            if rec.image_url:
                rec.image_preview = f"""
                        <img src="{rec.image_url}"
                             style="max-width:300px; max-height:300px;"/>
                    """
            else:
                rec.image_preview = ""

    def name_get(self):
        """
        Définit comment les enregistrements sont affichés
        dans les champs many2one
        """
        result = []
        for record in self:
            # Utiliser le champ prop comme nom d'affichage
            if record.prop:
                # Nettoyer et limiter le texte
                prop_text = str(record.prop).strip()
                name = prop_text[:50]  # Limite à 50 caractères

                # Ajouter le quartier pour plus de contexte
                if record.quartier:
                    name = f"{name} - {record.quartier}"
            else:
                name = "Sans nom"

            result.append((record.id, name))
        return result

    def action_valider(self):
        if any(rec.state == 'done' for rec in self):
            raise UserError("Impossible de valider : certains enregistrements sont déjà en état 'Terminé'.")

        sale_order_id = self.env.context.get('active_sale_order_id')

        if not sale_order_id:
            raise UserError("Aucun devis actif trouvé.")

        sale_order = self.env['sale.order'].browse(sale_order_id)

        nature_map = {
            'Bois': 'bois',
            'Béton': 'beton',
            'Beton': 'beton',
            'Métallique': 'metalique',
            'Métalique': 'metalique',
            'bois': 'bois',
            'beton': 'beton',
            'metalique': 'metalique',
        }

        support_map = {
            'Fixe': 'autre',
            'Mobile': 'autre',
            'Plaque amovible': 'autre',

            'Poteau': 'poteau',
            'Façade': 'facade',
            'Facade': 'facade',
            'Mur': 'mur',
            'Totem': 'totem',
            'Abribus': 'abribus',
            'Autre': 'autre',

            'poteau': 'poteau',
            'facade': 'facade',
            'mur': 'mur',
            'totem': 'totem',
            'abribus': 'abribus',
            'autre': 'autre',
        }

        for rec in self:
            if not rec.secteur:
                raise UserError("Le champ secteur est obligatoire.")

            if not rec.fokontany:
                raise UserError("Le champ fokontany est obligatoire.")

            if not rec.quartier:
                raise UserError("Le champ quartier est obligatoire.")

            surface_calculee = rec.longueur * rec.largeur

            order_line = self.env['sale.order.line'].create({
                'order_id': sale_order.id,
                'product_id': rec.product_id.id,
                'product_uom_qty': surface_calculee,
                'price_unit': rec.product_id.list_price,
                'product_uom': rec.product_id.uom_id.id,
                'name': f"Panneau {rec.longueur} x {rec.largeur} = {surface_calculee} m²",
            })

            self.env['installation.details'].create({
                'sale_order_id': sale_order.id,
                'sale_order_line_id': order_line.id,
                'product_id': rec.product_id.id,
                'fokontany': rec.fokontany,
                'quartier': rec.quartier,
                'secteur': rec.secteur,
                'proximite': rec.proximite,
                'latitude': rec.latitude,
                'longitude': rec.longitude,
                'date_installation': rec.date_installation or fields.Date.today(),

                # ✅ correction mapping sécurisé
                'nature': nature_map.get((rec.nature or '').strip(), 'metalique'),
                'support': support_map.get((rec.support or '').strip(), 'autre'),

                'line_ids': [(0, 0, {
                    'longueur': rec.longueur,
                    'largeur': rec.largeur,
                })],
            })

        self.write({'state': 'done'})

        sale_order.message_post(
            body=f"✅ {len(self)} panneau(x) ajouté(s) au devis depuis la base panneau."
        )

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'res_id': sale_order.id,
            'view_mode': 'form',
            'target': 'current',
        }