# -*- coding: utf-8 -*-
from odoo import api, fields, models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    # groups="hr.group_hr_user" comme les autres champs privés natifs de ce
    # modèle (ex: identification_id) : sans ça, tout utilisateur qui n'a pas
    # ce groupe perd l'accès en lecture au moindre champ hr.employee (même
    # "name"), car l'ORM regroupe la lecture de tous les champs "prefetch"
    # du même groupe, et hr.employee retombe alors sur le profil public
    # (hr.employee.public) qui ignore ces champs -> AccessError.
    corps_id = fields.Many2one(
        "hr.employee.corps", string="Corps", tracking=True,
        groups="hr.group_hr_user",
    )
    grade_id = fields.Many2one(
        "hr.employee.grade", string="Grade", tracking=True,
        groups="hr.group_hr_user",
    )
    cat_grade = fields.Selection(
        [
            ("I", "I"),
            ("II", "II"),
            ("III", "III"),
            ("IV", "IV"),
            ("V", "V"),
            ("VI", "VI"),
            ("VII", "VII"),
            ("VIII", "VIII"),
        ],
        string="Catégorie (indice)",
        tracking=True,
        groups="hr.group_hr_user",
    )
    categorie_agent = fields.Selection(
        [("fonctionnaire", "Fonctionnaire"), ("efa", "EFA")],
        string="Catégorie",
        tracking=True,
        groups="hr.group_hr_user",
    )
    matricule = fields.Char(
        string="Matricule", tracking=True, copy=False,
        groups="hr.group_hr_user",
    )
    date_effet = fields.Date(
        string="Date d'effet", tracking=True, groups="hr.group_hr_user",
    )
    date_embauche = fields.Date(
        string="Date d'embauche", tracking=True, groups="hr.group_hr_user",
    )

    # Valeurs par défaut à la création uniquement (n'écrasent jamais les
    # employés existants) : la quasi-totalité du personnel de la CUF réside
    # à Fianarantsoa (code postal 301).
    private_city = fields.Char(default="Fianarantsoa")
    private_zip = fields.Char(default="301")

    _sql_constraints = [
        (
            "matricule_uniq",
            "UNIQUE(matricule)",
            "Ce matricule est déjà attribué à un autre employé.",
        ),
    ]

    @api.model
    def name_search(self, name="", args=None, operator="ilike", limit=100):
        """Comportement inchangé partout ailleurs dans Odoo : la fonction
        n'est ajoutée au libellé que si l'appelant le demande explicitement
        via le contexte (ex: sélecteur "Représenté par" du module Rendez-vous),
        pour distinguer des employés homonymes sans modifier l'affichage
        standard (Paie, Feuilles de temps, etc.)."""
        results = super().name_search(name=name, args=args, operator=operator, limit=limit)
        if self.env.context.get("show_job_title_in_name_search") and results:
            job_title_by_id = {
                employee.id: employee.job_title
                for employee in self.browse([r[0] for r in results])
            }
            results = [
                (
                    employee_id,
                    "%s — %s" % (label, job_title_by_id[employee_id])
                    if job_title_by_id.get(employee_id)
                    else label,
                )
                for employee_id, label in results
            ]
        return results
