# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError

from ..models.appointment import DEFAULT_APPOINTMENT_DURATION


class AppointmentProposeWizard(models.TransientModel):
    _name = "appointment.propose.wizard"
    _description = "Proposer une autre heure pour un rendez-vous"

    appointment_id = fields.Many2one(
        "appointment.appointment", string="Rendez-vous", required=True
    )
    proposed_date_start = fields.Datetime(string="Nouvelle date/heure de début", required=True)
    proposed_date_end = fields.Datetime(string="Nouvelle date/heure de fin", required=True)
    propose_reason = fields.Text(string="Message pour la secrétaire")

    @api.onchange("proposed_date_start")
    def _onchange_proposed_date_start(self):
        """Même règle que sur la fiche rendez-vous : pré-remplit la nouvelle
        heure de fin à +30 min, modifiable ensuite librement par le manager
        tant qu'il ne change pas à nouveau la nouvelle heure de début."""
        if self.proposed_date_start:
            self.proposed_date_end = self.proposed_date_start + DEFAULT_APPOINTMENT_DURATION

    def action_confirm_proposal(self):
        self.ensure_one()
        self.appointment_id._check_is_manager()
        if self.proposed_date_end <= self.proposed_date_start:
            raise UserError(_("La date de fin doit être postérieure à la date de début."))
        if self.proposed_date_start < fields.Datetime.now():
            raise UserError(
                _("Impossible de proposer une date/heure déjà passée.")
            )
        conflicts = self.appointment_id._check_overlap(
            self.appointment_id.manager_id.id,
            self.proposed_date_start,
            self.proposed_date_end,
            exclude_id=self.appointment_id.id,
        )
        if conflicts:
            raise UserError(
                self.appointment_id._format_overlap_error(
                    conflicts,
                    self.appointment_id.manager_id.id,
                    self.proposed_date_start,
                    self.proposed_date_end,
                    exclude_id=self.appointment_id.id,
                )
            )
        self.appointment_id.write(
            {
                "state": "rescheduled",
                "proposed_date_start": self.proposed_date_start,
                "proposed_date_end": self.proposed_date_end,
                "propose_reason": self.propose_reason,
            }
        )
        self.appointment_id.message_post(
            body=_("Le manager propose une nouvelle heure : du %s au %s.")
            % (self.proposed_date_start, self.proposed_date_end)
        )
        self.appointment_id._send_reschedule_email()
        return {"type": "ir.actions.act_window_close"}
