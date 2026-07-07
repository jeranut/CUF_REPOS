# -*- coding: utf-8 -*-
{
    "name": "Appointment Approval",
    "version": "17.0.1.0.0",
    "category": "Productivity/Calendar",
    "summary": "Gestion de rendez-vous avec validation du manager (accepter / refuser / proposer une autre heure)",
    "description": """
Appointment Approval
=====================
Ce module permet à une secrétaire de saisir des rendez-vous dans un calendrier,
et à un manager/directeur de :

* Confirmer le rendez-vous
* Le refuser (avec motif)
* Proposer une autre heure (la secrétaire peut ensuite accepter ou refuser
  la nouvelle heure proposée)

Fonctionnalités :
-----------------
* Vue calendrier, liste, formulaire et kanban
* Suivi des états : Brouillon > En attente > Confirmé / Refusé / Re-proposé
* Chatter (mail.thread) pour tracer les échanges et notifier les parties
* Groupes de sécurité dédiés (Secrétaire / Manager)
* Règles d'accès : un manager ne voit que les rendez-vous où il est désigné
  comme responsable ; une secrétaire voit ceux qu'elle a créés
""",
    "author": "Micka",
    "license": "LGPL-3",
    "depends": ["base", "mail", "calendar", "hr"],
    "data": [
        "security/appointment_security.xml",
        "security/ir.model.access.csv",
        "data/mail_template_data.xml",
        "data/hr_employee_corps_data.xml",
        "data/hr_employee_grade_data.xml",
        "data/hr_department_data.xml",
        "wizard/appointment_refuse_wizard_views.xml",
        "wizard/appointment_propose_wizard_views.xml",
        "views/appointment_views.xml",
        "views/hr_employee_corps_grade_views.xml",
        "views/hr_employee_views.xml",
        "wizard/hr_employee_import_wizard_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "appointment_approval/static/src/js/appointment_calendar/appointment_calendar_common_popover.js",
            "appointment_approval/static/src/js/appointment_calendar/appointment_calendar_common_popover.xml",
            "appointment_approval/static/src/js/appointment_calendar/appointment_calendar_common_renderer.js",
            "appointment_approval/static/src/js/appointment_calendar/appointment_calendar_common_renderer.xml",
            "appointment_approval/static/src/js/appointment_calendar/appointment_calendar_renderer.js",
            "appointment_approval/static/src/js/appointment_calendar/appointment_calendar_controller.js",
            "appointment_approval/static/src/js/appointment_calendar/appointment_calendar_controller.xml",
            "appointment_approval/static/src/js/appointment_calendar/appointment_calendar_view.js",
            "appointment_approval/static/src/scss/appointment_calendar_legend.scss",
            "appointment_approval/static/src/scss/appointment_calendar_badge.scss",
            "appointment_approval/static/src/scss/appointment_calendar_popover.scss",
        ],
    },
    "installable": True,
    "application": True,
}
