/** @odoo-module **/

import { useRef } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { CalendarCommonPopover } from "@web/views/calendar/calendar_common/calendar_common_popover";
import { MultiRecordSelector } from "@web/core/record_selectors/multi_record_selector";

export class AppointmentCalendarCommonPopover extends CalendarCommonPopover {
    setup() {
        super.setup();
        this.user = useService("user");
        this.orm = useService("orm");
        this.actionService = useService("action");
        this.notification = useService("notification");
        this.representedEmployeesWrapperRef = useRef("representedEmployeesWrapper");
    }

    get isAppointmentManager() {
        const managerId = this.props.record.rawRecord.manager_id;
        return Boolean(managerId) && managerId[0] === this.user.userId;
    }

    get isAppointmentSecretary() {
        const secretaryId = this.props.record.rawRecord.secretary_id;
        return Boolean(secretaryId) && secretaryId[0] === this.user.userId;
    }

    get showAcceptButton() {
        return this.isAppointmentManager && this.props.record.rawRecord.state === "pending";
    }

    get showRefuseButton() {
        return (
            this.isAppointmentManager &&
            ["pending", "rescheduled"].includes(this.props.record.rawRecord.state)
        );
    }

    get showProposeButton() {
        // Une invitation n'a pas de logique de reprogrammation avec
        // contre-proposition : le bouton "Reporté" n'a de sens que pour un
        // rendez-vous classique (voir aussi le blocage côté serveur dans
        // action_open_propose_wizard).
        return (
            this.isAppointmentManager &&
            this.props.record.rawRecord.state === "pending" &&
            this.props.record.rawRecord.event_type !== "invitation"
        );
    }

    get showAcceptProposalButton() {
        return this.isAppointmentSecretary && this.props.record.rawRecord.state === "rescheduled";
    }

    get showRejectProposalButton() {
        return this.isAppointmentSecretary && this.props.record.rawRecord.state === "rescheduled";
    }

    get canEditRepresentedEmployees() {
        // Le champ "Représenté par" n'a de sens que pour une invitation, et
        // ne doit être modifiable que par le manager (même règle que
        // manager_notes, appliquée côté serveur dans
        // _check_manager_only_fields : le readonly ici n'est qu'une aide à
        // l'ergonomie, pas la protection réelle).
        return (
            this.isAppointmentManager &&
            this.props.record.rawRecord.event_type === "invitation"
        );
    }

    get representedEmployeesSummary() {
        const count = (this.props.record.rawRecord.represented_employee_ids || []).length;
        return count ? `${count} personne(s)` : "Non représenté";
    }

    async onRepresentedEmployeesUpdate(resIds) {
        await this.orm.write("appointment.appointment", [this.props.record.id], {
            represented_employee_ids: [[6, 0, resIds]],
        });
        await this.props.model.load();
    }

    onRepresentedEmployeesPointerDown() {
        // Contourne le `preventDefault()` global sur `pointerdown` de
        // CalendarCommonPopover.setup() (voir commentaire dans le xml) qui
        // empêche le focus natif du navigateur sur l'input de recherche.
        const input = this.representedEmployeesWrapperRef.el?.querySelector("input");
        if (input && document.activeElement !== input) {
            input.focus();
        }
    }

    async onClickAccept() {
        try {
            await this.orm.call("appointment.appointment", "action_confirm", [
                [this.props.record.id],
            ]);
            await this.props.model.load();
        } catch (error) {
            this.notification.add(error.data?.message || error.message, { type: "danger" });
        } finally {
            this.props.close();
        }
    }

    async onClickRefuse() {
        const action = await this.orm.call("appointment.appointment", "action_open_refuse_wizard", [
            [this.props.record.id],
        ]);
        this.props.close();
        this.actionService.doAction(action, {
            onClose: () => this.props.model.load(),
        });
    }

    async onClickPropose() {
        const action = await this.orm.call(
            "appointment.appointment",
            "action_open_propose_wizard",
            [[this.props.record.id]]
        );
        this.props.close();
        this.actionService.doAction(action, {
            onClose: () => this.props.model.load(),
        });
    }

    async onClickAcceptProposal() {
        try {
            await this.orm.call("appointment.appointment", "action_accept_proposal", [
                [this.props.record.id],
            ]);
            await this.props.model.load();
        } catch (error) {
            this.notification.add(error.data?.message || error.message, { type: "danger" });
        } finally {
            this.props.close();
        }
    }

    async onClickRejectProposal() {
        try {
            await this.orm.call("appointment.appointment", "action_reject_proposal", [
                [this.props.record.id],
            ]);
            await this.props.model.load();
        } catch (error) {
            this.notification.add(error.data?.message || error.message, { type: "danger" });
        } finally {
            this.props.close();
        }
    }
}
AppointmentCalendarCommonPopover.components = {
    ...CalendarCommonPopover.components,
    MultiRecordSelector,
};
AppointmentCalendarCommonPopover.subTemplates = {
    ...CalendarCommonPopover.subTemplates,
    body: "appointment_approval.AppointmentCalendarCommonPopover.body",
    footer: "appointment_approval.AppointmentCalendarCommonPopover.footer",
};
