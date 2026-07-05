/** @odoo-module **/

import { registry } from "@web/core/registry";
import { calendarView } from "@web/views/calendar/calendar_view";
import { AppointmentCalendarController } from "./appointment_calendar_controller";
import { AppointmentCalendarRenderer } from "./appointment_calendar_renderer";

export const appointmentCalendarView = {
    ...calendarView,
    Controller: AppointmentCalendarController,
    Renderer: AppointmentCalendarRenderer,
};

registry.category("views").add("appointment_calendar", appointmentCalendarView);
