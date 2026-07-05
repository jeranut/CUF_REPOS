from odoo import models, fields, api, _
from odoo.exceptions import UserError


class AccountMove(models.Model):
    _inherit = 'account.move'

    # -----------------------------
    # Champs
    # -----------------------------
    installation_id = fields.Many2one(
        'installation.details',
        string="Installation liée",
        readonly=True,
        compute='_compute_installation_id',
        store=True
    )
    numero_quittance = fields.Char(string="Numéro de quittance")
    date_quittance = fields.Date(string="Date de quittance")

    # -----------------------------
    # Compute installation liée
    # -----------------------------
    @api.depends('invoice_line_ids')
    def _compute_installation_id(self):
        for move in self:
            installations = self.env['installation.details'].search([('move_id', '=', move.id)])
            move.installation_id = installations[:1] if installations else False

    # -----------------------------
    # Vérification avant paiement
    # -----------------------------
    def _check_quittance_before_payment(self):
        for move in self:
            if not move.numero_quittance or not move.date_quittance:
                raise UserError(
                    _("Impossible d'enregistrer le paiement : le numéro et la date de quittance sont obligatoires.")
                )

    # -----------------------------
    # Hook : régularisation après paiement
    # -----------------------------
    def _compute_payment_state(self):
        super()._compute_payment_state()

        for move in self:
            if move.move_type != 'out_invoice':
                continue

            if move.payment_state == 'paid' and move.amount_residual == 0:
                installations = self.env['installation.details'].search([
                    ('move_id', '=', move.id)
                ])
                if installations:
                    installations.action_regularise()
                    move.message_post(body=_("Installations régularisées après paiement"))

    # -----------------------------
    # Action paiement
    # -----------------------------
    def action_register_payment(self):
        self._check_quittance_before_payment()
        res = super().action_register_payment()

        # Après paiement, régularisation
        for move in self:
            if move.payment_state == 'paid' and move.amount_residual == 0:
                installations = self.env['installation.details'].search([('move_id', '=', move.id)])
                if installations:
                    installations.action_regularise()
                    move.message_post(body=_("Installations régularisées après paiement"))
        return res

    # -----------------------------
    # Récupération des installations
    # -----------------------------
    def get_installation_details(self):
        """Récupère tous les détails d'installation liés à cette facture."""
        # Méthode 1: via le lien direct move_id
        installations_direct = self.env['installation.details'].search([('move_id', '=', self.id)])
        if installations_direct:
            return installations_direct

        # Méthode 2: via les lignes de vente (fallback)
        installations = self.env['installation.details'].browse([])
        for line in self.invoice_line_ids:
            for sale_line in line.sale_line_ids:
                if sale_line.installation_ids:
                    installations |= sale_line.installation_ids
        return installations

    # -----------------------------
    # Données pour avis de paiement
    # -----------------------------
    def get_avis_paiement_data(self):
        self.ensure_one()
        installations = self.get_installation_details()

        total_surface = sum(install.total_surface for install in installations)
        tarif_unitaire = self.amount_total_signed / total_surface if total_surface > 0 else 0

        def montant_en_lettres(nombre):
            if nombre == 0:
                return "zéro"
            nombre = int(round(nombre))
            unites = ["", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf"]
            dizaines = ["", "dix", "vingt", "trente", "quarante", "cinquante",
                        "soixante", "soixante-dix", "quatre-vingt", "quatre-vingt-dix"]
            specials = {11: "onze", 12: "douze", 13: "treize", 14: "quatorze", 15: "quinze",
                        16: "seize", 71: "soixante et onze", 72: "soixante-douze",
                        73: "soixante-treize", 74: "soixante-quatorze", 75: "soixante-quinze",
                        76: "soixante-seize", 91: "quatre-vingt-onze", 92: "quatre-vingt-douze",
                        93: "quatre-vingt-treize", 94: "quatre-vingt-quatorze", 95: "quatre-vingt-quinze",
                        96: "quatre-vingt-seize"}

            def convertir_sous_mille(n):
                if n == 0: return ""
                if n in specials: return specials[n]
                if n < 10:
                    return unites[n]
                elif n < 20:
                    return dizaines[1] + ("-" + unites[n - 10] if n > 10 else "")
                elif n < 100:
                    diz, unit = divmod(n, 10)
                    if diz == 7: return "soixante-" + unites[unit + 10] if unit > 0 else "soixante-dix"
                    if diz == 9: return "quatre-vingt-" + unites[unit + 10] if unit > 0 else "quatre-vingt-dix"
                    if unit == 0: return dizaines[diz]
                    if unit == 1 and diz != 8: return dizaines[diz] + " et un"
                    if diz == 8: return dizaines[diz] + "-vingts" if unit == 0 else dizaines[diz] + "-" + unites[unit]
                    return dizaines[diz] + "-" + unites[unit]
                else:
                    cent, reste = divmod(n, 100)
                    cent_str = ("cent" if cent == 1 else unites[cent] + " cent") if cent > 0 else ""
                    return cent_str + (" " + convertir_sous_mille(reste) if reste > 0 else "")

            result = ""
            for divisor, name in [(10 ** 9, "milliard"), (10 ** 6, "million"), (1000, "mille")]:
                if nombre >= divisor:
                    q, nombre = divmod(nombre, divisor)
                    result += (convertir_sous_mille(q) + " " + name + "s " if q > 1 else "un " + name + " ")
            if nombre > 0:
                result += convertir_sous_mille(nombre)
            return result.strip().capitalize()

        installations_data = []
        for install in installations:
            lignes = [{'longueur': l.longueur, 'largeur': l.largeur, 'surface': l.surface} for l in install.line_ids]
            installations_data.append({
                'record': install,
                'partner_name': install.partner_id.name if install.partner_id else '',
                'fokontany': install.fokontany or '',
                'secteur': install.secteur or '',
                'quartier': install.quartier or '',
                'proximite': install.proximite or '',
                'lignes': lignes,
                'total_surface': install.total_surface,
            })

        return {
            'installations': installations_data,
            'total_surface': total_surface,
            'tarif_unitaire': tarif_unitaire,
            'montant_lettres': montant_en_lettres(self.amount_total_signed),
            'nombre_panneaux': len(installations),
        }

    # -----------------------------
    # Génération avis de paiement
    # -----------------------------
    def action_generate_avis_paiement(self):
        installations = self.get_installation_details()
        if not installations:
            raise UserError(_("Aucun détail d'installation trouvé pour cette facture."))
        if self.state != 'posted':
            raise UserError(_("La facture doit être validée avant de générer l'avis de paiement."))

        return self.env.ref('cuf.action_report_avis_paiement').report_action(self)
