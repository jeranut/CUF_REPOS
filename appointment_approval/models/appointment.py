# -*- coding: utf-8 -*-
from datetime import timedelta

from odoo import api, fields, models, _
from odoo.exceptions import UserError, AccessError, ValidationError

DEFAULT_APPOINTMENT_DURATION = timedelta(minutes=30)

# Heures ouvrées par défaut utilisées par _find_next_available_slot : aucune
# configuration équivalente (société, calendrier de travail...) n'existe
# ailleurs dans le module, valeur à valider avec le métier si besoin.
WORK_DAY_START_HOUR = 8
WORK_DAY_END_HOUR = 18

# Fenêtre par défaut de recherche d'un créneau libre.
OVERLAP_SEARCH_WINDOW_DAYS = 7


class AppointmentAppointment(models.Model):
    _name = "appointment.appointment"
    _description = "Rendez-vous"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "date_start desc"

    _sql_constraints = [
        (
            "check_date_end_after_start",
            "CHECK(date_end > date_start)",
            "La date de fin doit être postérieure à la date de début.",
        ),
    ]

    name = fields.Char(string="Objet", required=True, tracking=True)
    event_type = fields.Selection(
        [("appointment", "Rendez-vous"), ("invitation", "Invitation")],
        string="Type d'événement",
        default="appointment",
        required=True,
        tracking=True,
    )
    partner_id = fields.Many2one(
        "res.partner", string="Visiteur / Client", tracking=True
    )
    represented_employee_ids = fields.Many2many(
        "hr.employee",
        string="Représenté par",
        tracking=True,
        help="Employé(s) qui représentera(ont) l'institution lors de ce rendez-vous.",
    )
    manager_notes = fields.Text(string="Observations / consignes spécifiques")
    is_manager = fields.Boolean(compute="_compute_is_manager")
    company_id = fields.Many2one(
        "res.company",
        string="Société",
        required=True,
        default=lambda self: self.env.company,
    )

    secretary_id = fields.Many2one(
        "res.users",
        string="Créé par (secrétaire)",
        default=lambda self: self.env.user,
        tracking=True,
        readonly=True,
    )
    manager_id = fields.Many2one(
        "res.users",
        string="Manager / Directeur",
        required=True,
        tracking=True,
    )

    date_start = fields.Datetime(string="Début", required=True, tracking=True)
    date_end = fields.Datetime(string="Fin", required=True, tracking=True)

    proposed_date_start = fields.Datetime(string="Nouvelle heure proposée (début)")
    proposed_date_end = fields.Datetime(string="Nouvelle heure proposée (fin)")
    propose_reason = fields.Text(string="Motif de la proposition")
    refusal_reason = fields.Text(string="Motif du refus")

    location = fields.Char(string="Lieu")
    notes = fields.Text(string="Notes internes")

    state = fields.Selection(
        [
            ("draft", "Brouillon"),
            ("pending", "En attente de validation"),
            ("rescheduled", "Nouvelle heure proposée"),
            ("confirmed", "Confirmé"),
            ("refused", "Refusé"),
        ],
        string="Statut",
        default="draft",
        tracking=True,
        group_expand="_expand_states",
    )

    color = fields.Integer(string="Couleur", compute="_compute_color", store=True)

    calendar_event_id = fields.Many2one(
        "calendar.event", string="Événement calendrier lié", readonly=True, copy=False
    )

    @api.model
    def _expand_states(self, states, domain, order):
        return [key for key, _val in self._fields["state"].selection]

    def _get_state_color_labels(self):
        """Mapping (event_type, state) → (couleur kanban native Odoo,
        libellé) : source unique utilisée à la fois par `_compute_color`
        (couleur des cartes calendrier/kanban) et par `get_calendar_legend`
        (légende de la vue calendrier), pour qu'il n'y ait jamais deux
        endroits à mettre à jour. Palette kanban native Odoo : 0=Aucune
        couleur, 1=Rouge, 2=Orange, 3=Jaune, 4=Cyan, 5=Violet clair,
        6=Amande, 7=Turquoise, 8=Bleu, 9=Framboise, 10=Vert, 11=Violet.

        Le rouge (1) de l'état "refused" est volontairement identique et
        partagé entre les deux types d'événement ("Refusé" ne doit apparaître
        qu'une seule fois dans la légende, voir `get_calendar_legend`).
        L'état "rescheduled" n'est normalement jamais atteignable pour une
        invitation (bouton "Reporté" masqué et action bloquée côté serveur) ;
        une entrée de repli est tout de même fournie pour ne jamais faire
        planter le calcul si ce cas apparaissait malgré tout en base.
        """
        return {
            ("appointment", "pending"): (10, _("Nouveau")),
            ("appointment", "rescheduled"): (8, _("Reporté")),
            ("appointment", "refused"): (1, _("Refusé")),
            ("appointment", "confirmed"): (0, _("Confirmé")),
            ("invitation", "pending"): (3, _("Nouvelle invitation")),
            ("invitation", "confirmed"): (4, _("Invitation acceptée")),
            ("invitation", "refused"): (1, _("Refusé")),
            ("invitation", "rescheduled"): (8, _("Reporté")),
        }

    @api.depends("state", "event_type")
    def _compute_color(self):
        state_colors = self._get_state_color_labels()
        for rec in self:
            color, _label = state_colors.get((rec.event_type, rec.state), (0, None))
            rec.color = color

    @api.model
    def get_calendar_legend(self):
        """Légende (event_type, état) → couleur → libellé pour la vue
        calendrier, dans l'ordre d'affichage voulu (mêmes données que
        `_compute_color`). Dédoublonnée sur (couleur, libellé) : l'entrée
        "Refusé", partagée par les deux types, n'apparaît qu'une seule fois.
        """
        legend = []
        seen = set()
        for (event_type, state), (color, label) in self._get_state_color_labels().items():
            key = (color, label)
            if key in seen:
                continue
            seen.add(key)
            legend.append(
                {"event_type": event_type, "state": state, "color": color, "label": label}
            )
        return legend

    def _compute_is_manager(self):
        is_mgr = self._is_manager_user()
        for rec in self:
            rec.is_manager = is_mgr

    def _is_manager_user(self):
        return self.env.user.has_group("appointment_approval.group_appointment_manager")

    # ---------------------------------------------------------
    # Onchange (UX formulaire)
    # ---------------------------------------------------------
    @api.onchange("date_start")
    def _onchange_date_start(self):
        """Pré-remplit la date de fin à date_start + 30 min dès que
        l'utilisateur saisit/modifie la date de début. Ne se déclenche que
        sur une modification active du champ (comportement natif des
        onchange Odoo) : la relecture d'une fiche existante ou la
        modification manuelle ultérieure de date_end ne redéclenchent pas ce
        calcul tant que date_start ne change pas à nouveau.
        """
        if self.date_start:
            self.date_end = self.date_start + DEFAULT_APPOINTMENT_DURATION

    # ---------------------------------------------------------
    # Contraintes / garde-fous
    # ---------------------------------------------------------
    @api.constrains("date_start", "date_end")
    def _check_dates(self):
        for rec in self:
            if rec.date_start and rec.date_end and rec.date_end <= rec.date_start:
                raise ValidationError(
                    _("La date de fin doit être postérieure à la date de début.")
                )

    @api.constrains("date_start")
    def _check_date_start_not_in_past(self):
        now = fields.Datetime.now()
        for rec in self:
            if rec.date_start and rec.date_start < now:
                raise ValidationError(
                    _("Impossible de planifier un rendez-vous à une date/heure déjà passée.")
                )

    @api.constrains("secretary_id", "manager_id")
    def _check_secretary_not_manager(self):
        for rec in self:
            if rec.secretary_id and rec.manager_id and rec.secretary_id == rec.manager_id:
                raise ValidationError(
                    _(
                        "La secrétaire qui crée le rendez-vous ne peut pas être "
                        "également le manager qui le valide."
                    )
                )

    @api.constrains("manager_id", "date_start", "date_end", "state")
    def _check_manager_overlap(self):
        """Filet de sécurité serveur : bloque toute écriture directe
        (création, import, modification manuelle de date_start/date_end en
        dehors des actions dédiées) qui chevaucherait un autre rendez-vous du
        même manager. Les actions elles-mêmes (action_confirm,
        action_confirm_proposal) appellent aussi _check_overlap en amont pour
        produire un message plus explicite avec suggestion de créneau ; cette
        contrainte reste la garantie qu'aucun chemin d'écriture ne peut la
        contourner."""
        for rec in self:
            if not rec.manager_id or rec.state == "refused":
                continue
            conflicts = rec._check_overlap(
                rec.manager_id.id, rec.date_start, rec.date_end, exclude_id=rec.id
            )
            if conflicts:
                raise ValidationError(
                    rec._format_overlap_error(
                        conflicts, rec.manager_id.id, rec.date_start, rec.date_end,
                        exclude_id=rec.id,
                    )
                )

    # ---------------------------------------------------------
    # Chevauchement de créneaux : détection + suggestion (centralisées ici,
    # réutilisées par la contrainte ci-dessus, action_confirm et le wizard de
    # proposition, pour n'avoir qu'un seul endroit à faire évoluer si la
    # règle change).
    # ---------------------------------------------------------
    def _check_overlap(self, manager_id, date_start, date_end, exclude_id=None):
        """Rendez-vous du manager `manager_id` qui chevauchent strictement
        l'intervalle [date_start, date_end[, à la minute près sur des
        datetime complets. Deux créneaux qui se touchent bord à bord (l'un
        finit à 10:00, l'autre commence à 10:00) ne sont PAS en conflit
        (comparaisons strictes '<' / '>'). Ignore uniquement les rendez-vous
        à l'état 'refused' ; exclut `exclude_id` (le rendez-vous en cours de
        modification, le cas échéant). Renvoie le recordset des conflits
        (potentiellement plusieurs), pas un simple booléen."""
        if not manager_id or not date_start or not date_end:
            return self.browse()
        if isinstance(manager_id, models.BaseModel):
            manager_id = manager_id.id
        domain = [
            ("manager_id", "=", manager_id),
            ("state", "!=", "refused"),
            ("date_start", "<", date_end),
            ("date_end", ">", date_start),
        ]
        if exclude_id:
            domain.append(("id", "!=", exclude_id))
        return self.search(domain)

    def _find_next_available_slot(
        self, manager_id, requested_start, duration,
        exclude_id=None, search_window_days=OVERLAP_SEARCH_WINDOW_DAYS,
    ):
        """Premier créneau de durée `duration` libre pour `manager_id`, à
        partir de `requested_start`, dans une fenêtre de
        `search_window_days` jours. Respecte les heures ouvrées
        WORK_DAY_START_HOUR/WORK_DAY_END_HOUR et ne propose jamais un horaire
        déjà passé. Avance directement à la fin du rendez-vous en conflit (ou
        au prochain jour ouvré) plutôt qu'un balayage minute par minute : au
        pire un saut par rendez-vous existant dans la fenêtre, jamais O(n
        minutes). Renvoie (start, end) ou None si rien de libre dans la
        fenêtre."""
        if isinstance(manager_id, models.BaseModel):
            manager_id = manager_id.id
        now = fields.Datetime.now()
        window_end = requested_start + timedelta(days=search_window_days)

        def _snap_to_working_hours(dt):
            work_start = dt.replace(hour=WORK_DAY_START_HOUR, minute=0, second=0, microsecond=0)
            work_end = dt.replace(hour=WORK_DAY_END_HOUR, minute=0, second=0, microsecond=0)
            if dt < work_start:
                return work_start
            if dt + duration > work_end:
                return (dt + timedelta(days=1)).replace(
                    hour=WORK_DAY_START_HOUR, minute=0, second=0, microsecond=0
                )
            return dt

        candidate = _snap_to_working_hours(max(requested_start, now))

        domain = [
            ("manager_id", "=", manager_id),
            ("state", "!=", "refused"),
            ("date_end", ">", candidate),
            ("date_start", "<", window_end),
        ]
        if exclude_id:
            domain.append(("id", "!=", exclude_id))
        existing = self.search(domain, order="date_start")

        while candidate + duration <= window_end:
            candidate = _snap_to_working_hours(candidate)
            slot_end = candidate + duration
            conflict = next(
                (appt for appt in existing if appt.date_start < slot_end and appt.date_end > candidate),
                None,
            )
            if not conflict:
                return candidate, slot_end
            candidate = conflict.date_end

        return None

    def _format_overlap_error(
        self, conflicts, manager_id, requested_start, requested_end, exclude_id=None,
    ):
        """Message d'erreur unique (rendez-vous en conflit + suggestion de
        créneau libre), réutilisé partout où _check_overlap détecte un
        conflit."""
        conflict = conflicts[0]
        message = _(
            "Impossible d'enregistrer ce créneau : il chevauche le rendez-vous "
            "\"%(name)s\" du %(date)s de %(start)s à %(end)s pour %(manager)s."
        ) % {
            "name": conflict.name,
            "date": conflict.date_start.strftime("%d/%m/%Y"),
            "start": conflict.date_start.strftime("%H:%M"),
            "end": conflict.date_end.strftime("%H:%M"),
            "manager": conflict.manager_id.name,
        }
        duration = requested_end - requested_start
        slot = self._find_next_available_slot(
            manager_id, requested_start, duration, exclude_id=exclude_id,
        )
        if slot:
            free_start, free_end = slot
            message += " " + _(
                "Créneau libre le plus proche : le %(date)s de %(start)s à %(end)s."
            ) % {
                "date": free_start.strftime("%d/%m/%Y"),
                "start": free_start.strftime("%H:%M"),
                "end": free_end.strftime("%H:%M"),
            }
        else:
            message += " " + _(
                "Aucun créneau libre trouvé dans les %(days)d prochains jours."
            ) % {"days": OVERLAP_SEARCH_WINDOW_DAYS}
        return message

    def _check_is_manager(self):
        self.ensure_one()
        if (
            self.env.user != self.manager_id
            and not self.env.user.has_group("appointment_approval.group_appointment_manager")
        ):
            raise AccessError(
                _("Seul le manager désigné pour ce rendez-vous peut effectuer cette action.")
            )

    def _check_is_secretary(self):
        self.ensure_one()
        if (
            self.env.user != self.secretary_id
            and not self.env.user.has_group("appointment_approval.group_appointment_manager")
        ):
            raise AccessError(
                _(
                    "Seule la secrétaire ayant créé ce rendez-vous (ou un manager) "
                    "peut effectuer cette action."
                )
            )

    _MANAGER_ONLY_FIELDS = ("represented_employee_ids", "manager_notes")

    def _check_manager_only_fields(self, vals):
        """`represented_employee_ids` et `manager_notes` ne concernent que les
        invitations et ne doivent être renseignés que par un manager. Contrôle
        serveur en plus du `readonly` côté vue, pour ne pas dépendre
        uniquement de l'interface (même logique que les autres garde-fous du
        module, ex: `unlink`)."""
        if not self._is_manager_user() and any(f in vals for f in self._MANAGER_ONLY_FIELDS):
            raise AccessError(
                _(
                    "Seul un manager peut renseigner les personnes invitées "
                    "ou les observations."
                )
            )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._check_manager_only_fields(vals)
        return super().create(vals_list)

    def write(self, vals):
        self._check_manager_only_fields(vals)
        return super().write(vals)

    # ---------------------------------------------------------
    # Actions - côté secrétaire
    # ---------------------------------------------------------
    def action_submit(self):
        """La secrétaire soumet le rendez-vous au manager."""
        for rec in self:
            if rec.state != "draft":
                continue
            rec.state = "pending"
            rec.message_post(
                body=_("Rendez-vous soumis à %s pour validation.") % rec.manager_id.name
            )

    def action_accept_proposal(self):
        """La secrétaire accepte la nouvelle heure proposée par le manager."""
        for rec in self:
            rec._check_is_secretary()
            if rec.state != "rescheduled":
                raise UserError(_("Il n'y a pas de proposition en attente sur ce rendez-vous."))
            rec.write(
                {
                    "date_start": rec.proposed_date_start,
                    "date_end": rec.proposed_date_end,
                    "proposed_date_start": False,
                    "proposed_date_end": False,
                    "state": "confirmed",
                }
            )
            rec.message_post(body=_("Nouvelle heure acceptée par la secrétaire."))
            rec._sync_calendar_event()

    def action_reject_proposal(self):
        """La secrétaire refuse la nouvelle heure proposée : le rendez-vous est refusé."""
        for rec in self:
            rec._check_is_secretary()
            if rec.state != "rescheduled":
                raise UserError(_("Il n'y a pas de proposition en attente sur ce rendez-vous."))
            rec.write(
                {
                    "state": "refused",
                    "proposed_date_start": False,
                    "proposed_date_end": False,
                }
            )
            rec.message_post(body=_("Nouvelle heure proposée refusée par la secrétaire."))
            rec._send_refusal_email()

    # ---------------------------------------------------------
    # Actions - côté manager
    # ---------------------------------------------------------
    def action_confirm(self):
        """Le manager confirme directement le rendez-vous."""
        for rec in self:
            rec._check_is_manager()
            if rec.state != "pending":
                raise UserError(
                    _(
                        "Seul un rendez-vous en attente peut être confirmé directement. "
                        "Si une nouvelle heure a été proposée, c'est à la secrétaire "
                        "de l'accepter ou de la refuser."
                    )
                )
            conflicts = rec._check_overlap(
                rec.manager_id.id, rec.date_start, rec.date_end, exclude_id=rec.id
            )
            if conflicts:
                raise UserError(
                    rec._format_overlap_error(
                        conflicts, rec.manager_id.id, rec.date_start, rec.date_end,
                        exclude_id=rec.id,
                    )
                )
            rec.state = "confirmed"
            rec.message_post(body=_("Rendez-vous confirmé par le manager."))
            rec._sync_calendar_event()

    def action_open_refuse_wizard(self):
        """Ouvre le wizard de refus (avec motif)."""
        self.ensure_one()
        self._check_is_manager()
        return {
            "type": "ir.actions.act_window",
            "name": _("Refuser le rendez-vous"),
            "res_model": "appointment.refuse.wizard",
            "view_mode": "form",
            "views": [[False, "form"]],
            "target": "new",
            "context": {"default_appointment_id": self.id},
        }

    def action_open_propose_wizard(self):
        """Ouvre le wizard de proposition d'une nouvelle heure."""
        self.ensure_one()
        self._check_is_manager()
        if self.event_type == "invitation":
            raise UserError(
                _("Une invitation ne peut pas faire l'objet d'une contre-proposition d'heure.")
            )
        return {
            "type": "ir.actions.act_window",
            "name": _("Proposer une autre heure"),
            "res_model": "appointment.propose.wizard",
            "view_mode": "form",
            "views": [[False, "form"]],
            "target": "new",
            "context": {
                "default_appointment_id": self.id,
                "default_proposed_date_start": self.date_start,
                "default_proposed_date_end": self.date_end,
            },
        }

    # ---------------------------------------------------------
    # Intégration calendrier
    # ---------------------------------------------------------
    def _sync_calendar_event(self):
        """Crée ou met à jour l'événement calendar.event une fois confirmé."""
        Event = self.env["calendar.event"]
        for rec in self:
            vals = {
                "name": rec.name,
                "start": rec.date_start,
                "stop": rec.date_end,
                "location": rec.location,
                "partner_ids": [(6, 0, (rec.partner_id | rec.manager_id.partner_id).ids)],
            }
            if rec.calendar_event_id:
                rec.calendar_event_id.write(vals)
            else:
                rec.calendar_event_id = Event.create(vals)

    def action_reset_to_draft(self):
        for rec in self:
            rec._check_is_manager()
            rec.state = "draft"

    # ---------------------------------------------------------
    # Notifications email
    # ---------------------------------------------------------
    def _send_appointment_email(self, xml_id):
        template = self.env.ref(xml_id, raise_if_not_found=False)
        if not template:
            return
        for rec in self:
            if rec.partner_id and rec.partner_id.email:
                template.send_mail(rec.id, force_send=True)

    def _send_refusal_email(self):
        self._send_appointment_email("appointment_approval.mail_template_appointment_refused")

    def _send_reschedule_email(self):
        self._send_appointment_email("appointment_approval.mail_template_appointment_rescheduled")

    # ---------------------------------------------------------
    # Suppression
    # ---------------------------------------------------------
    def unlink(self):
        is_manager = self.env.user.has_group("appointment_approval.group_appointment_manager")
        for rec in self:
            if rec.state == "confirmed" and not is_manager:
                raise UserError(
                    _(
                        "Un rendez-vous confirmé ne peut pas être supprimé. "
                        "Refusez-le d'abord si nécessaire."
                    )
                )
        events = self.mapped("calendar_event_id")
        res = super().unlink()
        events.unlink()
        return res
