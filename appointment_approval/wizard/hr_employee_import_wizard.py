# -*- coding: utf-8 -*-
import base64
import datetime
import io

from odoo import api, fields, models
from odoo.exceptions import UserError

from . import cuf_org_reference as org

try:
    import xlrd
    from xlrd import xlsx  # noqa: F401  (enregistre le support .xlsx dans xlrd)
except ImportError:
    xlrd = None

try:
    import xlsxwriter
except ImportError:
    xlsxwriter = None

IMPORT_HEADERS = [
    "direction", "service", "matricule", "nom_prenoms", "fonction",
    "cat_grade", "categorie", "corps", "grade", "date_effet",
    "date_naissance", "lieu_naissance", "date_embauche", "sexe",
]

CAT_GRADE_VALUES = {"I", "II", "III", "IV", "V", "VI", "VII", "VIII"}
CATEGORIE_MAP = {"FONCTIONNAIRE": "fonctionnaire", "EFA": "efa"}
SEXE_MAP = {"M": "male", "F": "female"}


def _cell_str(cell):
    value = cell.value
    if value is None or value == "":
        return ""
    if isinstance(value, float):
        if value.is_integer():
            return str(int(value))
        return str(value)
    return str(value).strip()


class HrEmployeeImportWizard(models.TransientModel):
    _name = "hr.employee.import.wizard"
    _description = "Import du personnel communal (CUF)"

    import_file = fields.Binary(string="Fichier Excel (.xlsx)")
    import_filename = fields.Char(string="Nom du fichier")
    state = fields.Selection(
        [("draft", "Brouillon"), ("validated", "Validé"), ("done", "Importé")],
        default="draft",
    )
    line_ids = fields.One2many(
        "hr.employee.import.wizard.line", "wizard_id", string="Lignes"
    )
    count_total = fields.Integer(readonly=True)
    count_valid = fields.Integer(readonly=True)
    count_warning = fields.Integer(readonly=True)
    count_error = fields.Integer(readonly=True)
    count_new_corps = fields.Integer(readonly=True)
    count_new_grade = fields.Integer(readonly=True)
    count_dept_unmatched = fields.Integer(readonly=True)
    result_summary = fields.Text(readonly=True, string="Résultat")

    # ------------------------------------------------------------------
    # Téléchargement du modèle
    # ------------------------------------------------------------------
    def action_download_template(self):
        self.ensure_one()
        if xlsxwriter is None:
            raise UserError("La librairie xlsxwriter n'est pas installée sur le serveur.")
        content = self._generate_template_xlsx()
        attachment = self.env["ir.attachment"].create({
            "name": "modele_import_employes_cuf.xlsx",
            "type": "binary",
            "datas": base64.b64encode(content),
            "res_model": self._name,
            "res_id": self.id,
            "mimetype": (
                "application/vnd.openxmlformats-officedocument"
                ".spreadsheetml.sheet"
            ),
        })
        return {
            "type": "ir.actions.act_url",
            "url": "/web/content/%s?download=true" % attachment.id,
            "target": "self",
        }

    def _generate_template_xlsx(self):
        buffer = io.BytesIO()
        workbook = xlsxwriter.Workbook(buffer, {"in_memory": True})

        header_fmt = workbook.add_format({"bold": True, "bg_color": "#D9E1F2", "border": 1})
        cell_fmt = workbook.add_format({"border": 1})

        sheet = workbook.add_worksheet("Import")
        listes = workbook.add_worksheet("Listes")
        listes.hide()

        direction_names = sorted({org.NAME_BY_XMLID[x] for x in org.TOP_LEVEL_XMLIDS})
        service_names = sorted({org.NAME_BY_XMLID[x] for x in org.SERVICE_LEVEL_XMLIDS})
        for i, dname in enumerate(direction_names):
            listes.write(i, 0, dname)
        for i, sname in enumerate(service_names):
            listes.write(i, 1, sname)
        listes.write(0, 2, "M")
        listes.write(1, 2, "F")
        listes.write(0, 3, "Fonctionnaire")
        listes.write(1, 3, "EFA")

        comments = {
            "direction": "Nom officiel de la Direction (voir liste déroulante).\nExemple : Direction des Affaires Financières",
            "service": "Nom officiel du Service ou Bureau (voir liste déroulante).\nLaisser vide si l'employé est rattaché directement au niveau Direction.\nExemple : Service des Affaires Financières",
            "matricule": "Identifiant unique de l'employé.\nSert de clé pour la mise à jour (pas de doublon si le fichier est réimporté).\nExemple : 00001",
            "nom_prenoms": "Nom et prénoms complets.\nExemple : RAKOTO Jean",
            "fonction": "Intitulé du poste occupé.\nExemple : Chef de service",
            "cat_grade": "Catégorie/indice, de I à VIII.\nExemple : III",
            "categorie": "Fonctionnaire ou EFA (voir liste déroulante).",
            "corps": "Corps de l'agent.\nSera automatiquement rattaché à la liste de référence existante, ou créé si absent (à vérifier ensuite).\nExemple : Opérateur",
            "grade": "Grade de l'agent.\nSera automatiquement rattaché à la liste de référence existante, ou créé si absent (à vérifier ensuite).\nExemple : 2e C 3e E",
            "date_effet": "Date d'effet, format AAAA-MM-JJ.\nExemple : 2020-01-15",
            "date_naissance": "Date de naissance, format AAAA-MM-JJ.\nExemple : 1985-06-20",
            "lieu_naissance": "Lieu de naissance.\nExemple : Fianarantsoa",
            "date_embauche": "Date d'embauche, format AAAA-MM-JJ.\nExemple : 2010-09-01",
            "sexe": "M ou F (voir liste déroulante).",
        }
        example_row = {
            "direction": "Direction des Affaires Financières",
            "service": "Service des Affaires Financières",
            "matricule": "00001",
            "nom_prenoms": "RAKOTO Jean",
            "fonction": "Chef de service",
            "cat_grade": "III",
            "categorie": "Fonctionnaire",
            "corps": "Opérateur",
            "grade": "2e C 3e E",
            "date_effet": "2020-01-15",
            "date_naissance": "1985-06-20",
            "lieu_naissance": "Fianarantsoa",
            "date_embauche": "2010-09-01",
            "sexe": "M",
        }

        for col, header in enumerate(IMPORT_HEADERS):
            sheet.write(0, col, header, header_fmt)
            sheet.write_comment(0, col, comments[header], {"width": 260, "height": 120})
            sheet.write(1, col, example_row[header], cell_fmt)
            sheet.set_column(col, col, 22)

        n_rows = 400
        sheet.data_validation(1, IMPORT_HEADERS.index("direction"), n_rows, IMPORT_HEADERS.index("direction"), {
            "validate": "list",
            "source": "=Listes!$A$1:$A$%d" % len(direction_names),
        })
        sheet.data_validation(1, IMPORT_HEADERS.index("service"), n_rows, IMPORT_HEADERS.index("service"), {
            "validate": "list",
            "source": "=Listes!$B$1:$B$%d" % len(service_names),
        })
        sheet.data_validation(1, IMPORT_HEADERS.index("sexe"), n_rows, IMPORT_HEADERS.index("sexe"), {
            "validate": "list",
            "source": "=Listes!$C$1:$C$2",
        })
        sheet.data_validation(1, IMPORT_HEADERS.index("categorie"), n_rows, IMPORT_HEADERS.index("categorie"), {
            "validate": "list",
            "source": "=Listes!$D$1:$D$2",
        })

        workbook.close()
        return buffer.getvalue()

    # ------------------------------------------------------------------
    # Lecture / validation
    # ------------------------------------------------------------------
    def action_validate(self):
        self.ensure_one()
        if xlrd is None:
            raise UserError("La librairie xlrd (support .xlsx) n'est pas installée sur le serveur.")
        if not self.import_file:
            raise UserError("Merci de sélectionner un fichier à importer.")

        self.line_ids.unlink()

        book = xlrd.open_workbook(file_contents=base64.b64decode(self.import_file))
        sheet = book.sheet_by_index(0)
        headers = [_cell_str(sheet.cell(0, c)).strip().lower() for c in range(sheet.ncols)]
        col_index = {}
        for header in IMPORT_HEADERS:
            if header not in headers:
                raise UserError(
                    "Colonne manquante dans le fichier : '%s'. "
                    "Utilisez le modèle d'import fourni." % header
                )
            col_index[header] = headers.index(header)

        corps_existing = {
            org.normalize(r.name): r for r in self.env["hr.employee.corps"].search([])
        }
        grade_existing = {
            org.normalize(r.name): r for r in self.env["hr.employee.grade"].search([])
        }
        new_corps_names = {}
        new_grade_names = {}
        seen_matricules = {}

        line_vals = []
        for row_idx in range(1, sheet.nrows):
            raw = {
                header: _cell_str(sheet.cell(row_idx, col_index[header]))
                for header in IMPORT_HEADERS
            }
            if not any(raw.values()):
                continue  # ligne vide, ignorée silencieusement

            errors = []
            warnings = []

            matricule = raw["matricule"]
            if matricule:
                mat_norm = org.normalize(matricule)
                if mat_norm in seen_matricules:
                    errors.append(
                        "matricule dupliqué dans le fichier (déjà utilisé à la ligne %d)"
                        % seen_matricules[mat_norm]
                    )
                else:
                    seen_matricules[mat_norm] = row_idx + 1
            else:
                warnings.append(
                    "matricule non renseigné : employé importé sans clé de "
                    "mise à jour, à compléter ultérieurement"
                )

            if not raw["nom_prenoms"]:
                errors.append("nom et prénoms manquant")

            # Sexe
            sexe_value = ""
            if raw["sexe"]:
                sexe_norm = org.normalize(raw["sexe"])
                if sexe_norm in SEXE_MAP:
                    sexe_value = SEXE_MAP[sexe_norm]
                else:
                    errors.append("sexe invalide : '%s' (attendu M ou F)" % raw["sexe"])

            # Catégorie (Fonctionnaire / EFA)
            categorie_value = ""
            if raw["categorie"]:
                cat_norm = org.normalize(raw["categorie"])
                if cat_norm in CATEGORIE_MAP:
                    categorie_value = CATEGORIE_MAP[cat_norm]
                else:
                    errors.append(
                        "categorie invalide : '%s' (attendu Fonctionnaire ou EFA)"
                        % raw["categorie"]
                    )

            # Cat_grade (I à VIII) : hors liste -> avertissement, pas bloquant
            cat_grade_value = ""
            if raw["cat_grade"]:
                cg_norm = org.normalize(raw["cat_grade"])
                if cg_norm in CAT_GRADE_VALUES:
                    cat_grade_value = cg_norm
                else:
                    warnings.append(
                        "cat_grade '%s' hors de la liste I-VIII, laissé vide"
                        % raw["cat_grade"]
                    )

            # Dates
            date_effet, err = self._parse_date(raw["date_effet"])
            if err:
                errors.append("date_effet mal formatée : '%s' (attendu AAAA-MM-JJ)" % raw["date_effet"])
            date_naissance, err = self._parse_date(raw["date_naissance"])
            if err:
                errors.append("date_naissance mal formatée : '%s' (attendu AAAA-MM-JJ)" % raw["date_naissance"])
            date_embauche, err = self._parse_date(raw["date_embauche"])
            if err:
                errors.append("date_embauche mal formatée : '%s' (attendu AAAA-MM-JJ)" % raw["date_embauche"])

            # Corps / Grade
            corps_id, corps_will_create = self._stage_reference(
                raw["corps"], corps_existing, new_corps_names
            )
            grade_id, grade_will_create = self._stage_reference(
                raw["grade"], grade_existing, new_grade_names
            )

            # Département (direction / service)
            dept_xmlid, dept_message, dept_is_error = self._resolve_department(
                raw["direction"], raw["service"]
            )
            if dept_is_error:
                errors.append(dept_message)
            elif dept_message:
                warnings.append(dept_message)

            if errors:
                status = "error"
                message = " ; ".join(errors)
            elif warnings:
                status = "warning"
                message = " ; ".join(warnings)
            else:
                status = "ok"
                message = ""

            line_vals.append({
                "row_number": row_idx + 1,
                "direction_raw": raw["direction"],
                "service_raw": raw["service"],
                "matricule": matricule,
                "nom_prenoms": raw["nom_prenoms"],
                "fonction": raw["fonction"],
                "corps_raw": raw["corps"],
                "grade_raw": raw["grade"],
                "cat_grade_value": cat_grade_value,
                "categorie_value": categorie_value,
                "sexe_value": sexe_value,
                "lieu_naissance": raw["lieu_naissance"],
                "date_effet": date_effet,
                "date_naissance": date_naissance,
                "date_embauche": date_embauche,
                "department_xmlid": dept_xmlid or "",
                "corps_will_be_created": corps_will_create,
                "grade_will_be_created": grade_will_create,
                "status": status,
                "message": message,
            })

        self.line_ids = [(0, 0, vals) for vals in line_vals]

        self.count_total = len(line_vals)
        self.count_valid = sum(1 for v in line_vals if v["status"] == "ok")
        self.count_warning = sum(1 for v in line_vals if v["status"] == "warning")
        self.count_error = sum(1 for v in line_vals if v["status"] == "error")
        self.count_new_corps = len(new_corps_names)
        self.count_new_grade = len(new_grade_names)
        self.count_dept_unmatched = sum(
            1 for v in line_vals
            if v["status"] == "warning" and "sans équivalent officiel" in v["message"]
        )

        self.result_summary = self._build_summary_text(line_vals, new_corps_names, new_grade_names)
        self.state = "validated"
        return self._reopen_view()

    def _parse_date(self, raw_value):
        if not raw_value:
            return False, False
        try:
            return datetime.datetime.strptime(raw_value.strip(), "%Y-%m-%d").date(), False
        except ValueError:
            return False, True

    def _stage_reference(self, raw_value, existing_by_norm, staged_by_norm):
        """Ne crée rien : indique juste si une création sera nécessaire à la
        confirmation (comptage/prévisualisation dans le résumé)."""
        norm = org.normalize(raw_value)
        if not norm:
            return False, False
        if norm in existing_by_norm:
            return existing_by_norm[norm].id, False
        staged_by_norm.setdefault(norm, raw_value.strip())
        return False, True

    def _resolve_department(self, direction_raw, service_raw):
        """Retourne (external_id_ou_None, message_ou_vide, is_error)."""
        dir_norm = org.normalize(direction_raw)
        svc_norm = org.normalize(service_raw)

        if svc_norm and svc_norm in org.SERVICE_RAW_TO_XMLID:
            return org.SERVICE_RAW_TO_XMLID[svc_norm], "", False

        direction_xmlid = org.DIRECTION_RAW_TO_XMLID.get(dir_norm)

        if not svc_norm or svc_norm == org.DIRECT_ATTACHMENT_LABEL:
            if direction_xmlid:
                return direction_xmlid, "", False
            return None, (
                "direction '%s' non reconnue dans l'organigramme officiel, "
                "à corriger ou confirmer manuellement" % direction_raw
            ), True

        if svc_norm in org.SERVICE_RAW_UNMATCHED:
            if direction_xmlid:
                return direction_xmlid, (
                    "à valider manuellement : service '%s' sans équivalent officiel "
                    "(employé rattaché provisoirement au niveau Direction)" % service_raw
                ), False
            return None, (
                "direction '%s' non reconnue et service '%s' sans équivalent officiel"
                % (direction_raw, service_raw)
            ), True

        # Service non reconnu, ni dans la correspondance ni dans la liste des
        # services sans équivalent connu.
        if direction_xmlid:
            return direction_xmlid, (
                "service '%s' non reconnu dans l'organigramme officiel, "
                "à corriger ou confirmer manuellement (employé rattaché provisoirement "
                "au niveau Direction)" % service_raw
            ), False
        return None, (
            "direction '%s' et service '%s' non reconnus dans l'organigramme officiel"
            % (direction_raw, service_raw)
        ), True

    def _build_summary_text(self, line_vals, new_corps_names, new_grade_names):
        lines = [
            "%d ligne(s) lues." % len(line_vals),
            "%d valide(s), %d avec avertissement (importable), %d en erreur (non importée)." % (
                sum(1 for v in line_vals if v["status"] == "ok"),
                sum(1 for v in line_vals if v["status"] == "warning"),
                sum(1 for v in line_vals if v["status"] == "error"),
            ),
            "%d valeur(s) de Corps à créer automatiquement : %s" % (
                len(new_corps_names), ", ".join(sorted(new_corps_names.values())) or "-"
            ),
            "%d valeur(s) de Grade à créer automatiquement : %s" % (
                len(new_grade_names), ", ".join(sorted(new_grade_names.values())) or "-"
            ),
            "",
        ]
        error_lines = [v for v in line_vals if v["status"] == "error"]
        if error_lines:
            lines.append("Lignes en erreur :")
            for v in error_lines:
                lines.append("  Ligne %d (matricule %s) : %s" % (
                    v["row_number"], v["matricule"] or "?", v["message"]
                ))
            lines.append("")
        warning_lines = [v for v in line_vals if v["status"] == "warning"]
        if warning_lines:
            lines.append("Lignes avec avertissement (seront importées) :")
            for v in warning_lines:
                lines.append("  Ligne %d (matricule %s) : %s" % (
                    v["row_number"], v["matricule"] or "?", v["message"]
                ))
        return "\n".join(lines)

    def _reopen_view(self):
        return {
            "type": "ir.actions.act_window",
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "target": "new",
        }

    # ------------------------------------------------------------------
    # Confirmation / import définitif
    # ------------------------------------------------------------------
    def action_confirm_import(self):
        self.ensure_one()
        if self.state != "validated":
            raise UserError("Merci de valider le fichier avant de confirmer l'import.")

        corps_existing = {
            org.normalize(r.name): r for r in self.env["hr.employee.corps"].search([])
        }
        grade_existing = {
            org.normalize(r.name): r for r in self.env["hr.employee.grade"].search([])
        }

        created = 0
        updated = 0
        for line in self.line_ids.filtered(lambda l: l.status in ("ok", "warning")):
            corps = self._get_or_create_reference(
                "hr.employee.corps", line.corps_raw, corps_existing
            )
            grade = self._get_or_create_reference(
                "hr.employee.grade", line.grade_raw, grade_existing
            )
            department = (
                self.env.ref("appointment_approval.%s" % line.department_xmlid, raise_if_not_found=False)
                if line.department_xmlid else False
            )

            vals = {
                "name": line.nom_prenoms,
                "job_title": line.fonction or False,
                "matricule": line.matricule or False,
                "department_id": department.id if department else False,
                "corps_id": corps.id if corps else False,
                "grade_id": grade.id if grade else False,
                "cat_grade": line.cat_grade_value or False,
                "categorie_agent": line.categorie_value or False,
                "gender": line.sexe_value or False,
                "birthday": line.date_naissance or False,
                "place_of_birth": line.lieu_naissance or False,
                "date_embauche": line.date_embauche or False,
                "date_effet": line.date_effet or False,
            }

            employee = False
            if line.matricule:
                employee = self.env["hr.employee"].search(
                    [("matricule", "=", line.matricule)], limit=1
                )
            if employee:
                employee.write(vals)
                updated += 1
            else:
                self.env["hr.employee"].create(vals)
                created += 1

        self.result_summary = (self.result_summary or "") + (
            "\n\nImport confirmé : %d employé(s) créé(s), %d mis à jour." % (created, updated)
        )
        self.state = "done"
        return self._reopen_view()

    def _get_or_create_reference(self, model_name, raw_value, existing_by_norm):
        norm = org.normalize(raw_value)
        if not norm:
            return False
        record = existing_by_norm.get(norm)
        if record:
            return record
        record = self.env[model_name].create({"name": raw_value.strip()})
        existing_by_norm[norm] = record
        return record


class HrEmployeeImportWizardLine(models.TransientModel):
    _name = "hr.employee.import.wizard.line"
    _description = "Ligne d'import du personnel communal (CUF)"
    _order = "row_number"

    wizard_id = fields.Many2one(
        "hr.employee.import.wizard", required=True, ondelete="cascade"
    )
    row_number = fields.Integer(string="Ligne")
    direction_raw = fields.Char(string="Direction (fichier)")
    service_raw = fields.Char(string="Service (fichier)")
    matricule = fields.Char()
    nom_prenoms = fields.Char()
    fonction = fields.Char()
    corps_raw = fields.Char(string="Corps (fichier)")
    grade_raw = fields.Char(string="Grade (fichier)")
    cat_grade_value = fields.Char(string="Cat_grade résolu")
    categorie_value = fields.Char(string="Catégorie résolue")
    sexe_value = fields.Char(string="Sexe résolu")
    lieu_naissance = fields.Char()
    date_effet = fields.Date()
    date_naissance = fields.Date()
    date_embauche = fields.Date()
    department_xmlid = fields.Char(string="Département résolu (technique)")
    corps_will_be_created = fields.Boolean(string="Corps à créer")
    grade_will_be_created = fields.Boolean(string="Grade à créer")
    status = fields.Selection(
        [("ok", "Valide"), ("warning", "Avertissement"), ("error", "Erreur")]
    )
    message = fields.Char(string="Détail")
