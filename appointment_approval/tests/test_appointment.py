# -*- coding: utf-8 -*-
from datetime import datetime, timedelta

from psycopg2 import IntegrityError

from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import Form, TransactionCase
from odoo.tools import mute_logger


@tagged('post_install', '-at_install')
class TestAppointment(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Users = cls.env['res.users'].with_context(no_reset_password=True)
        group_secretary = cls.env.ref('appointment_approval.group_appointment_secretary')
        group_manager = cls.env.ref('appointment_approval.group_appointment_manager')

        cls.secretary = Users.create({
            'name': 'Secrétaire Test',
            'login': 'secretary_test',
            'email': 'secretary_test@example.com',
            'groups_id': [(6, 0, [group_secretary.id])],
        })
        cls.manager = Users.create({
            'name': 'Manager Test',
            'login': 'manager_test',
            'email': 'manager_test@example.com',
            'groups_id': [(6, 0, [group_manager.id])],
        })
        cls.other_secretary = Users.create({
            'name': 'Autre Secrétaire',
            'login': 'other_secretary_test',
            'email': 'other_secretary_test@example.com',
            'groups_id': [(6, 0, [group_secretary.id])],
        })
        cls.partner = cls.env['res.partner'].create({
            'name': 'Client Test',
            'email': 'client_test@example.com',
        })

        cls.start = datetime.now() + timedelta(days=1)
        cls.stop = cls.start + timedelta(hours=1)

    def _create_appointment(self, **kwargs):
        vals = {
            'name': 'RDV test',
            'partner_id': self.partner.id,
            'manager_id': self.manager.id,
            'secretary_id': self.secretary.id,
            'date_start': self.start,
            'date_end': self.stop,
        }
        vals.update(kwargs)
        return self.env['appointment.appointment'].with_user(self.secretary).create(vals)

    # ------------------------------------------------------------------
    # Constraints
    # ------------------------------------------------------------------
    @mute_logger('odoo.sql_db')
    def test_date_end_before_start_raises(self):
        # Le contrôle est fait à la fois côté ORM (ValidationError, ex: lors
        # d'un write() qui ne touche pas les deux champs en une seule requête)
        # et côté base de données (contrainte SQL CHECK, qui remonte comme une
        # IntegrityError lors d'un create() direct hors du cycle RPC habituel,
        # normalement converti en ValidationError par le dispatcher RPC).
        with self.assertRaises(Exception) as cm:
            self._create_appointment(date_start=self.stop, date_end=self.start)
        self.assertIsInstance(cm.exception, (ValidationError, IntegrityError))

    def test_manager_cannot_be_secretary(self):
        with self.assertRaises(ValidationError):
            self._create_appointment(secretary_id=self.manager.id)

    def test_overlapping_appointments_for_same_manager_blocked(self):
        appt = self._create_appointment()
        appt.action_submit()
        with self.assertRaises(ValidationError):
            self._create_appointment(
                name='RDV chevauchant',
                date_start=self.start + timedelta(minutes=30),
                date_end=self.stop + timedelta(minutes=30),
            ).action_submit()

    def test_date_start_in_past_raises(self):
        past = datetime.now() - timedelta(days=1)
        with self.assertRaises(ValidationError):
            self._create_appointment(date_start=past, date_end=past + timedelta(hours=1))

    def test_editing_unrelated_field_on_past_appointment_allowed(self):
        # Un rendez-vous historique (déjà dans le passé) doit rester
        # modifiable tant qu'on ne touche pas à date_start : on simule ce cas
        # via une mise à jour SQL directe (la contrainte Python empêcherait
        # de le faire créer par l'ORM avec une date déjà passée).
        appt = self._create_appointment()
        past_start = datetime.now() - timedelta(days=10)
        past_end = past_start + timedelta(hours=1)
        self.env.cr.execute(
            "UPDATE appointment_appointment SET date_start = %s, date_end = %s WHERE id = %s",
            (past_start, past_end, appt.id),
        )
        appt.invalidate_recordset()
        self.assertLess(appt.date_start, datetime.now())
        appt.write({'notes': 'Note ajoutée après coup'})
        self.assertEqual(appt.notes, 'Note ajoutée après coup')

    def test_onchange_date_start_prefills_date_end_then_stays_editable(self):
        with Form(self.env['appointment.appointment'].with_user(self.secretary)) as form:
            form.name = 'RDV onchange'
            form.manager_id = self.manager
            form.date_start = self.start
            self.assertEqual(form.date_end, self.start + timedelta(minutes=30))
            custom_end = self.start + timedelta(hours=2)
            form.date_end = custom_end
            self.assertEqual(form.date_end, custom_end)

    def test_propose_wizard_onchange_prefills_end(self):
        appt = self._create_appointment()
        appt.action_submit()
        with Form(
            self.env['appointment.propose.wizard'].with_context(default_appointment_id=appt.id)
        ) as form:
            new_start = self.start + timedelta(days=2)
            form.proposed_date_start = new_start
            self.assertEqual(form.proposed_date_end, new_start + timedelta(minutes=30))

    def test_propose_wizard_rejects_past_date(self):
        appt = self._create_appointment()
        appt.action_submit()
        past = datetime.now() - timedelta(days=1)
        wizard = self.env['appointment.propose.wizard'].with_user(self.manager).create({
            'appointment_id': appt.id,
            'proposed_date_start': past,
            'proposed_date_end': past + timedelta(hours=1),
        })
        with self.assertRaises(UserError):
            wizard.action_confirm_proposal()

    # ------------------------------------------------------------------
    # Workflow: submit -> confirm
    # ------------------------------------------------------------------
    def test_workflow_submit_then_confirm(self):
        appt = self._create_appointment()
        appt.action_submit()
        self.assertEqual(appt.state, 'pending')
        appt.with_user(self.manager).action_confirm()
        self.assertEqual(appt.state, 'confirmed')
        self.assertTrue(appt.calendar_event_id)

    # ------------------------------------------------------------------
    # Workflow: submit -> refuse
    # ------------------------------------------------------------------
    def test_workflow_submit_then_refuse(self):
        appt = self._create_appointment()
        appt.action_submit()
        wizard = self.env['appointment.refuse.wizard'].with_user(self.manager).create({
            'appointment_id': appt.id,
            'refusal_reason': 'Indisponible',
        })
        wizard.action_confirm_refusal()
        self.assertEqual(appt.state, 'refused')
        self.assertEqual(appt.refusal_reason, 'Indisponible')

    # ------------------------------------------------------------------
    # Workflow: submit -> propose -> accept
    # ------------------------------------------------------------------
    def test_workflow_submit_propose_accept(self):
        appt = self._create_appointment()
        appt.action_submit()
        new_start = self.start + timedelta(days=1)
        new_stop = new_start + timedelta(hours=1)
        wizard = self.env['appointment.propose.wizard'].with_user(self.manager).create({
            'appointment_id': appt.id,
            'proposed_date_start': new_start,
            'proposed_date_end': new_stop,
        })
        wizard.action_confirm_proposal()
        self.assertEqual(appt.state, 'rescheduled')

        appt.with_user(self.secretary).action_accept_proposal()
        self.assertEqual(appt.state, 'confirmed')
        self.assertEqual(appt.date_start, new_start)
        self.assertEqual(appt.date_end, new_stop)
        self.assertFalse(appt.proposed_date_start)

    # ------------------------------------------------------------------
    # Workflow: submit -> propose -> reject
    # ------------------------------------------------------------------
    def test_workflow_submit_propose_reject(self):
        appt = self._create_appointment()
        appt.action_submit()
        new_start = self.start + timedelta(days=1)
        new_stop = new_start + timedelta(hours=1)
        wizard = self.env['appointment.propose.wizard'].with_user(self.manager).create({
            'appointment_id': appt.id,
            'proposed_date_start': new_start,
            'proposed_date_end': new_stop,
        })
        wizard.action_confirm_proposal()

        appt.with_user(self.secretary).action_reject_proposal()
        self.assertEqual(appt.state, 'refused')

    # ------------------------------------------------------------------
    # Security
    # ------------------------------------------------------------------
    def test_non_manager_cannot_confirm(self):
        appt = self._create_appointment()
        appt.action_submit()
        with self.assertRaises(AccessError):
            appt.with_user(self.other_secretary).action_confirm()

    def test_non_manager_cannot_reset_to_draft(self):
        appt = self._create_appointment()
        appt.action_submit()
        appt.with_user(self.manager).action_confirm()
        with self.assertRaises(AccessError):
            appt.with_user(self.secretary).action_reset_to_draft()

    def test_other_secretary_cannot_accept_proposal(self):
        appt = self._create_appointment()
        appt.action_submit()
        new_start = self.start + timedelta(days=1)
        wizard = self.env['appointment.propose.wizard'].with_user(self.manager).create({
            'appointment_id': appt.id,
            'proposed_date_start': new_start,
            'proposed_date_end': new_start + timedelta(hours=1),
        })
        wizard.action_confirm_proposal()
        with self.assertRaises(AccessError):
            appt.with_user(self.other_secretary).action_accept_proposal()

    def test_cannot_confirm_directly_from_rescheduled(self):
        appt = self._create_appointment()
        appt.action_submit()
        new_start = self.start + timedelta(days=1)
        wizard = self.env['appointment.propose.wizard'].with_user(self.manager).create({
            'appointment_id': appt.id,
            'proposed_date_start': new_start,
            'proposed_date_end': new_start + timedelta(hours=1),
        })
        wizard.action_confirm_proposal()
        with self.assertRaises(UserError):
            appt.with_user(self.manager).action_confirm()

    def test_secretary_cannot_delete_confirmed_appointment(self):
        appt = self._create_appointment()
        appt.action_submit()
        appt.with_user(self.manager).action_confirm()
        with self.assertRaises(UserError):
            appt.with_user(self.secretary).unlink()

    # ------------------------------------------------------------------
    # Type d'événement "Invitation"
    # ------------------------------------------------------------------
    def test_invitation_colors_distinct_and_shared_refused(self):
        appt = self._create_appointment(event_type='invitation')
        appt.action_submit()
        self.assertEqual(appt.color, 3)  # Nouvelle invitation

        appt.with_user(self.manager).action_confirm()
        self.assertEqual(appt.color, 4)  # Invitation acceptée

        wizard = self.env['appointment.refuse.wizard'].with_user(self.manager).create({
            'appointment_id': appt.id,
            'refusal_reason': 'Indisponible',
        })
        wizard.action_confirm_refusal()
        self.assertEqual(appt.color, 1)  # Même rouge que pour un rendez-vous refusé

        rdv = self._create_appointment(name='RDV refusé')
        rdv.action_submit()
        rdv_wizard = self.env['appointment.refuse.wizard'].with_user(self.manager).create({
            'appointment_id': rdv.id,
            'refusal_reason': 'Indisponible',
        })
        rdv_wizard.action_confirm_refusal()
        self.assertEqual(rdv.color, appt.color)

    def test_invitation_propose_wizard_blocked(self):
        appt = self._create_appointment(event_type='invitation')
        appt.action_submit()
        with self.assertRaises(UserError):
            appt.with_user(self.manager).action_open_propose_wizard()

    def test_invitation_refuse_reuses_same_wizard(self):
        appt = self._create_appointment(event_type='invitation')
        appt.action_submit()
        action = appt.with_user(self.manager).action_open_refuse_wizard()
        self.assertEqual(action['res_model'], 'appointment.refuse.wizard')
        wizard = self.env['appointment.refuse.wizard'].with_user(self.manager).create({
            'appointment_id': appt.id,
            'refusal_reason': 'Créneau complet',
        })
        wizard.action_confirm_refusal()
        self.assertEqual(appt.state, 'refused')

    def test_manager_only_fields_blocked_for_secretary(self):
        partner2 = self.env['res.partner'].create({'name': 'Invité Test'})
        appt = self._create_appointment(event_type='invitation')
        with self.assertRaises(AccessError):
            appt.with_user(self.secretary).write({'invited_partner_ids': [(6, 0, [partner2.id])]})
        with self.assertRaises(AccessError):
            self._create_appointment(
                event_type='invitation',
                name='RDV invitation 2',
                manager_notes='Prévoir la salle',
            )

    def test_manager_can_set_invitation_fields(self):
        partner2 = self.env['res.partner'].create({'name': 'Invité Test'})
        appt = self._create_appointment(event_type='invitation')
        appt.with_user(self.manager).write({
            'invited_partner_ids': [(6, 0, [partner2.id])],
            'manager_notes': 'Prévoir la salle de réunion',
        })
        self.assertEqual(appt.invited_partner_ids, partner2)
        self.assertEqual(appt.manager_notes, 'Prévoir la salle de réunion')

    def test_calendar_legend_has_no_duplicate_refused_entry(self):
        legend = self.env['appointment.appointment'].get_calendar_legend()
        self.assertEqual(len(legend), 6)
        labels = [item['label'] for item in legend]
        self.assertEqual(labels.count('Refusé'), 1)
