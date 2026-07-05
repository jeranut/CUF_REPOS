# -*- coding: utf-8 -*-
from odoo import fields, models, _


class AppointmentRefuseWizard(models.TransientModel):
    _name = "appointment.refuse.wizard"
    _description = "Refuser un rendez-vous"

    appointment_id = fields.Many2one(
        "appointment.appointment", string="Rendez-vous", required=True
    )
    refusal_reason = fields.Text(string="Motif du refus", required=True)

    def action_confirm_refusal(self):
        self.ensure_one()
        self.appointment_id._check_is_manager()
        self.appointment_id.write(
            {
                "state": "refused",
                "refusal_reason": self.refusal_reason,
            }
        )
        self.appointment_id.message_post(
            body=_("Rendez-vous refusé par le manager. Motif : %s") % self.refusal_reason
        )
        self.appointment_id._send_refusal_email()
        return {"type": "ir.actions.act_window_close"}
