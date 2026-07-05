/** @odoo-module **/

import { CalendarCommonRenderer } from "@web/views/calendar/calendar_common/calendar_common_renderer";
import { AppointmentCalendarCommonPopover } from "./appointment_calendar_common_popover";

export class AppointmentCalendarCommonRenderer extends CalendarCommonRenderer {
    get options() {
        return {
            ...super.options,
            // Par défaut, FullCalendar (slotEventOverlap: true) superpose les
            // rendez-vous simultanés en doublant leur largeur au lieu de les
            // afficher proprement côte à côte, ce qui les rend illisibles.
            slotEventOverlap: false,
            // Une hauteur minimale plus grande laisse la place au texte
            // (nom du rendez-vous, visiteur) une fois les créneaux étroits.
            timeGridEventMinHeight: 30,
        };
    }
}
AppointmentCalendarCommonRenderer.components = {
    ...CalendarCommonRenderer.components,
    Popover: AppointmentCalendarCommonPopover,
};
AppointmentCalendarCommonRenderer.eventTemplate =
    "appointment_approval.AppointmentCalendarCommonRenderer.event";
