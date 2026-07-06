from markupsafe import Markup

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError

from ..utils.mapping import normalize_nature, normalize_support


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
    installation_details_ids = fields.One2many(
        'installation.details', 'installation_base_id',
        string='Installations générées',
    )

    # Localisation
    fokontany = fields.Char(string='Fokontany (ancien, texte libre)', tracking=True)
    fokontany_id = fields.Many2one('cuf.fokontany', string='Fokontany', tracking=True)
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
        """Mettre en brouillon.

        Bloqué si une installation déjà générée depuis cette fiche a une
        facture liée : repasser en brouillon permettrait de relancer le
        traitement et de dupliquer le panneau (nouveau devis/nouvelle
        installation) alors que la facturation a déjà eu lieu.
        """
        for record in self:
            facturees = record.installation_details_ids.filtered('move_id')
            if facturees:
                raise UserError(_(
                    "Impossible de repasser cette fiche en brouillon : "
                    "l'installation générée (%(ref)s) est déjà liée à la "
                    "facture %(facture)s."
                ) % {
                    'ref': facturees[0].reference,
                    'facture': facturees[0].move_id.display_name,
                })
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

    def action_view_installation_details(self):
        """Ouvre les installations générées depuis cette fiche (bouton
        intelligent du formulaire)."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("Installations générées"),
            'res_model': 'installation.details',
            'view_mode': 'tree,form',
            'domain': [('installation_base_id', '=', self.id)],
        }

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
        api_key = self.env['ir.config_parameter'].sudo().get_param('cuf.google_maps_api_key')
        for rec in self:
            if not (rec.latitude and rec.longitude):
                rec.satellite_image = '<div>Pas de coordonnées</div>'
            elif not api_key:
                rec.satellite_image = '<div>%s</div>' % _(
                    "Clé API Google Maps non configurée. Réglages > Panneaux Pub CUF, "
                    "ou Réglages > Technique > Paramètres système (clé "
                    "'cuf.google_maps_api_key')."
                )
            else:
                rec.satellite_image = f'''
                        <iframe width="100%" height="400" frameborder="0" style="border:0; border-radius:8px;"
                            src="https://www.google.com/maps/embed/v1/place?key={api_key}&q={rec.latitude},{rec.longitude}&maptype=satellite"
                            allowfullscreen>
                        </iframe>
                    '''

    @api.depends('image_url')
    def _compute_image_preview(self):
        for rec in self:
            url = (rec.image_url or '').strip()
            if not url:
                rec.image_preview = ""
            elif not url.startswith(('http://', 'https://')):
                rec.image_preview = '<div>%s</div>' % _("URL d'image invalide")
            else:
                rec.image_preview = Markup(
                    '<img src="%s" style="max-width:300px; max-height:300px;"/>'
                ) % url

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
                'installation_base_id': rec.id,
                'product_id': rec.product_id.id,
                'fokontany': rec.fokontany,
                'fokontany_id': rec.fokontany_id.id if rec.fokontany_id else False,
                'quartier': rec.quartier,
                'secteur': rec.secteur,
                'proximite': rec.proximite,
                'latitude': rec.latitude,
                'longitude': rec.longitude,
                'date_installation': rec.date_installation or fields.Date.today(),

                # mapping mutualisé avec sale_wizard_base.py (cuf/utils/mapping.py)
                'nature': normalize_nature(rec.nature),
                'support': normalize_support(rec.support),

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