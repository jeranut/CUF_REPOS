/** @odoo-module **/

import { CalendarController } from "@web/views/calendar/calendar_controller";

import { onWillStart } from "@odoo/owl";

export class AppointmentCalendarController extends CalendarController {
    setup() {
        // `this.orm` est déjà initialisé par CalendarController.setup().
        super.setup();
        this.legend = [];
        onWillStart(async () => {
            this.legend = await this.orm.call("appointment.appointment", "get_calendar_legend", []);
        });
    }
}
AppointmentCalendarController.template = "appointment_approval.AppointmentCalendarController";
