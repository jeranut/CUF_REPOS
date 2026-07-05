/** @odoo-module **/

import { CalendarRenderer } from "@web/views/calendar/calendar_renderer";
import { AppointmentCalendarCommonRenderer } from "./appointment_calendar_common_renderer";

export class AppointmentCalendarRenderer extends CalendarRenderer {}
AppointmentCalendarRenderer.components = {
    ...CalendarRenderer.components,
    day: AppointmentCalendarCommonRenderer,
    week: AppointmentCalendarCommonRenderer,
    month: AppointmentCalendarCommonRenderer,
};
