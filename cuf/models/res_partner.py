# -*- coding: utf-8 -*-
from odoo import fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    # Renomme uniquement le libellé affiché pour la valeur 'company' du
    # widget radio natif (Particulier / Société -> Particulier / Institution).
    # La valeur stockée en base reste 'company' : ne change rien pour le
    # reste d'Odoo (ventes, comptabilité...) qui teste company_type.
    company_type = fields.Selection(
        selection_add=[('company', 'Institution')],
        ondelete={'company': 'cascade'},
    )

    # ---------------------------------------------------------
    # Type d'utilisateur : deux jeux de valeurs distincts selon le type de
    # contact, jamais affichés en même temps (voir la vue héritée).
    # ---------------------------------------------------------
    # `string` distinct au niveau modèle (évite l'avertissement Odoo sur les
    # libellés dupliqués, utilisé par l'export/l'assistant de champs) ; la
    # vue réaffiche "Type d'utilisateur" pour les deux via son propre
    # attribut `string`, identique à l'écran.
    individual_user_type = fields.Selection(
        [
            ('proprietaire', 'Propriétaire'),
            ('cliente', 'Cliente'),
            ('courtiere', 'Courtière'),
        ],
        string="Type d'utilisateur (Particulier)",
    )
    institution_user_type = fields.Selection(
        [
            ('contribuable', 'Contribuable'),
            ('employe', 'Employé'),
            ('executif', 'Exécutif'),
            ('conseille', 'Conseillé'),
        ],
        string="Type d'utilisateur (Institution)",
    )

    # ---------------------------------------------------------
    # Identité - Particulier
    # ---------------------------------------------------------
    cin_number = fields.Char(string="Titulaire de la CIN N°")
    cin_issue_date = fields.Date(string="Délivrée le")
    cin_issue_place = fields.Char(string="À")

    # ---------------------------------------------------------
    # Identité - Institution
    # ---------------------------------------------------------
    nif = fields.Char(string="NIF")
    legal_form = fields.Char(string="Forme juridique")
    currency_id = fields.Many2one(
        'res.currency',
        string="Devise",
        default=lambda self: self.env.company.currency_id,
    )
    share_capital = fields.Monetary(string="Au capital de", currency_field='currency_id')
    stat_number = fields.Char(string="STAT")
    rcs_number = fields.Char(string="RCS")
    representative_partner_id = fields.Many2one(
        'res.partner',
        string="Représentant",
        domain="[('is_company', '=', False)]",
    )
    representative_capacity = fields.Char(string="En qualité de")
