# Appointment Approval (Odoo 17)

Module squelette : gestion de rendez-vous avec validation manager.

## Workflow

1. La **secrétaire** crée un rendez-vous (vue calendrier, liste ou formulaire) → état `Brouillon`.
2. Elle clique sur **Soumettre au manager** → état `En attente`.
3. Le **manager** (désigné sur le champ "Manager / Directeur") peut :
   - **Confirmer** → état `Confirmé` (un `calendar.event` est créé/synchronisé automatiquement) ;
   - **Refuser** (wizard avec motif obligatoire) → état `Refusé` ;
   - **Proposer une autre heure** (wizard avec nouvelle date/heure + message) → état `Nouvelle heure proposée`.
4. Si une nouvelle heure a été proposée, la **secrétaire** peut :
   - **Accepter** → le rendez-vous prend la nouvelle heure et passe `Confirmé` ;
   - **Refuser** → le rendez-vous passe `Refusé`.

Le manager désigné peut aussi confirmer, refuser ou proposer une autre heure
directement **depuis la popup de la vue calendrier** (voir "Vue calendrier"
ci-dessous), sans ouvrir la fiche complète ; la secrétaire désignée peut de
la même façon accepter/refuser une nouvelle heure proposée.

## Type d'événement : Rendez-vous vs Invitation

Chaque enregistrement a un champ `event_type` (radio boutons, en haut du
formulaire) : **Rendez-vous** (comportement décrit ci-dessus, inchangé) ou
**Invitation**. Le type est modifiable par la secrétaire uniquement tant que
l'enregistrement est à l'état `Brouillon` (`readonly="state != 'draft'"`),
pour ne pas pouvoir changer de type une fois le workflow engagé.

Pour une **invitation** :
- Côté secrétaire, la saisie est strictement identique à un rendez-vous
  (objet, lieu, dates, notes) — aucun champ supplémentaire requis.
- Côté manager, le bouton **"Proposer une autre heure" (Reporté) est masqué**
  et bloqué côté serveur (`action_open_propose_wizard` lève une erreur si
  `event_type = 'invitation'`) : une invitation n'a pas de logique de
  contre-proposition. **Accepter** et **Refuser** fonctionnent exactement
  comme pour un rendez-vous — le refus réutilise le même wizard avec motif
  (`appointment.refuse.wizard`), rien n'est dupliqué.
- Deux champs supplémentaires, visibles uniquement pour ce type
  (`invisible="event_type != 'invitation'"`), modifiables uniquement par un
  manager :
  - `represented_employee_ids` (Many2many `hr.employee`, libellé **"Représenté
    par"** — pointe vers les employés de la commune, pas des contacts
    génériques ; recherche/autocomplete affichant nom + fonction via
    `hr.employee#name_search` avec le contexte
    `show_job_title_in_name_search`) ;
  - `manager_notes` (Text, "Observations / consignes spécifiques").
  La restriction manager-only est appliquée à **deux niveaux** : `readonly`
  côté vue (via un champ calculé `is_manager`) pour l'ergonomie, et un
  contrôle serveur dans `create()`/`write()` (`_check_manager_only_fields`)
  qui lève une `AccessError` si une secrétaire tente de les modifier via
  l'API/RPC — le `readonly` d'une vue ne protège jamais un appel de méthode
  direct, seul le contrôle serveur est une vraie garantie de sécurité.
- **"Représenté par" dans la popover du calendrier** : ce champ many2many
  n'est plus affiché via la liste générique de champs de la popover (son
  widget n'y était ni éditable, ni capable de résoudre les noms en lecture
  seule — juste un tooltip "Aucun enregistrement"). Il est maintenant rendu
  dans un bloc dédié (nouvel override `web.CalendarCommonPopover.body` dans
  `appointment_calendar_common_popover.xml`) :
  - pour le **manager**, un widget `MultiRecordSelector` (le composant
    natif Odoo de sélection multiple avec tags + recherche, utilisé tel
    quel, sans nouveau composant) permet d'ajouter/retirer des contacts
    directement dans la popover ; chaque changement déclenche un `write()`
    immédiat (sauvegarde sans ouvrir le formulaire complet) puis recharge
    le calendrier ;
  - pour la **secrétaire**, un simple texte en lecture seule ("X
    personne(s)" / "Non représenté").
  Vérifié côté serveur (via `odoo-bin shell`) : le format de commande envoyé
  par ce widget (`[[6, 0, ids]]`) persiste correctement (ajout puis
  remplacement complet de la sélection), et une secrétaire reste bloquée par
  `_check_manager_only_fields` même en forçant l'appel `write()` directement.

## Vue calendrier

- Les rendez-vous simultanés sur un même créneau sont maintenant affichés
  **côte à côte** au lieu de se chevaucher. Par défaut, FullCalendar (le
  composant utilisé par la vue calendrier d'Odoo) double la largeur de
  chaque événement en cas de chevauchement (option `slotEventOverlap` activée
  par défaut dans Odoo 17, jamais désactivée par le core) — ce qui rend
  illisibles 3-4 rendez-vous au même horaire. Ce module désactive ce
  comportement (`slotEventOverlap: false`) et augmente la hauteur minimale
  d'un événement (`timeGridEventMinHeight`), uniquement pour la vue
  calendrier des rendez-vous (aucun impact sur les autres vues calendrier de
  l'instance, ex: l'app Réunions).
- En cliquant sur un rendez-vous dans le calendrier, la popup affiche des
  boutons contextuels en plus de "Modifier"/"Supprimer" :
  - **Accepter** / **Refuser** / **Reporté** : visibles uniquement pour le
    manager désigné du rendez-vous (`manager_id`), et uniquement quand une
    action est possible (Accepter et Reporté : état "En attente" ; Refuser :
    état "En attente" ou "Nouvelle heure proposée"). "Refuser" et "Reporté"
    ouvrent les mêmes wizards (motif obligatoire / nouvelle date + message)
    que depuis la fiche complète.
  - **Accepter la nouvelle heure** / **Refuser la nouvelle heure** : visibles
    uniquement pour la secrétaire désignée (`secretary_id`) du rendez-vous,
    et uniquement à l'état "Nouvelle heure proposée". La popup affiche aussi
    la date proposée et le message du manager dans ce cas.
  - Ces boutons sont implémentés par un composant JS dédié
    (`appointment_calendar_common_popover.js`) qui n'affecte que la vue
    calendrier de ce module (`js_class="appointment_calendar"`), jamais la
    vue calendrier standard d'Odoo.
- Un rendez-vous à l'état "Nouvelle heure proposée" affiche un badge rouge
  **"Reprogrammé"** directement sur sa carte dans le calendrier, visible sans
  clic. Il disparaît automatiquement dès que la secrétaire accepte ou refuse
  (le calendrier se recharge après chaque action de la popup).
- Chaque carte affiche des icônes (calendrier / horloge / visiteurs) à côté
  de l'heure de début, l'heure de fin et le nom du visiteur. En vue Mois,
  faute de place, seules les icônes restent visibles (sans le texte) — les
  icônes ne disparaissent jamais.
- **Couleur des cartes selon le statut ET le type d'événement** (palette
  kanban native Odoo) :

  | Type | État | Couleur (index) | Libellé légende |
  |---|---|---|---|
  | Rendez-vous | pending | Vert (10) | Nouveau |
  | Rendez-vous | rescheduled | Bleu (8) | Reporté |
  | Rendez-vous | refused | Rouge (1) | Refusé |
  | Rendez-vous | confirmed | Aucune couleur (0) | Confirmé |
  | Invitation | pending | Jaune (3) | Nouvelle invitation |
  | Invitation | confirmed | Cyan (4) | Invitation acceptée |
  | Invitation | refused | Rouge (1), **identique** au rendez-vous refusé | Refusé (même entrée, pas de doublon) |

  Le mapping (type, état) → couleur → libellé est centralisé dans une seule
  méthode Python, `AppointmentAppointment._get_state_color_labels()`
  (`models/appointment.py`) : c'est la source unique utilisée à la fois par
  `_compute_color` (couleur réelle des cartes/kanban) et par
  `get_calendar_legend()` (méthode `@api.model` exposée en RPC, consommée
  par la légende ci-dessous, qui dédoublonne automatiquement l'entrée
  "Refusé" partagée). Rien n'est recopié en dur côté JS.
- Sur la carte, l'icône "personnes" affiche le nom du visiteur pour un
  rendez-vous, ou "X personne(s)" / "Non représenté" pour une invitation
  (`rawRecord.represented_employee_ids.length`) — vocabulaire harmonisé avec le
  libellé "Représenté par" (l'ancien texte "invité(s)" a été retiré partout).
- **Légende des couleurs** affichée juste sous la barre d'outils du
  calendrier (boutons Semaine/Mois/Aujourd'hui), uniquement sur la vue
  calendrier de ce module : 6 pastilles + libellés (les 4 précédentes plus
  "Nouvelle invitation" et "Invitation acceptée"), qui passent à la ligne
  proprement si la largeur d'écran est insuffisante. Implémentée via un
  nouveau composant
  `AppointmentCalendarController` (extension de `CalendarController`, pas de
  modification des fichiers natifs) qui appelle `get_calendar_legend()` au
  chargement de la vue.
  - Note technique : les classes natives `o_calendar_color_N` ne s'appliquent
    qu'à l'intérieur du widget FullCalendar (`.fc-view`) ; en dehors (dans
    l'en-tête), elles ne produisent aucune couleur. Un petit fichier SCSS
    dédié (`appointment_calendar_legend.scss`) reproduit exactement le même
    calcul de couleur ("mélange à 55% avec le blanc") que celui utilisé pour
    le fond réel des événements, afin que les pastilles de la légende
    correspondent pixel pour pixel aux couleurs des cartes.

## Installation

1. Copier le dossier `appointment_approval` dans votre dossier d'addons custom
   (ex: `jeranut/eat-odoo17-custom`).
2. Mettre à jour la liste des apps, puis installer **Appointment Approval**.
3. Aller dans **Réglages > Utilisateurs > Groupes** pour assigner :
   - **Rendez-vous / Secrétaire** aux personnes qui saisissent les rendez-vous ;
   - **Rendez-vous / Manager / Directeur** aux personnes qui valident.

## Pistes d'amélioration (non incluses dans ce squelette)

- Notifications SMS automatiques (l'email est désormais géré, voir plus bas).
- Vue portail pour que le client suive l'état de sa demande.
- Lien direct avec `res.partner` pour l'historique des rendez-vous par client.

## Corrections et évolutions apportées (revue de code)

Cette section documente les changements de comportement fonctionnel apportés
au squelette initial, suite à une revue complète du module.

### Failles de sécurité corrigées

- **`action_reset_to_draft`** ne vérifiait pas l'appelant : n'importe quel
  utilisateur ayant un accès en écriture (ex: une secrétaire, via l'API/RPC
  en contournant l'interface où le bouton est masqué) pouvait repasser un
  rendez-vous confirmé en brouillon. La méthode appelle désormais
  `_check_is_manager()`.
- **`action_accept_proposal` / `action_reject_proposal`** ne vérifiaient pas
  que l'appelant était bien la secrétaire concernée (ou un manager) ; ajout
  d'un contrôle `_check_is_secretary()` en défense en profondeur, en plus des
  règles d'accès (`ir.rule`).
- **Suppression** : une secrétaire peut désormais supprimer les rendez-vous
  qu'elle a créés (utile pour corriger une erreur de saisie), mais plus un
  rendez-vous **confirmé** (`unlink()` bloque ce cas pour les non-managers).
  Auparavant elle ne pouvait supprimer aucun rendez-vous, ce qui était trop
  restrictif ; un manager reste libre de supprimer un rendez-vous confirmé
  (l'événement `calendar.event` lié est alors nettoyé automatiquement).

### Bugs fonctionnels corrigés

- **`action.views is undefined` (TypeError JS au clic sur "Refuser"/"Reporté"
  dans la popup)** : `action_open_refuse_wizard()` et
  `action_open_propose_wizard()` retournaient un dict `ir.actions.act_window`
  construit en Python avec seulement `view_mode` et pas `views`. En Odoo 17,
  quand une méthode appelée par un bouton (ou par `orm.call` + `doAction`
  depuis du JS) renvoie une action à la volée, le client ne déduit plus
  `views` à partir de `view_mode` seul — `_preprocessAction` plante sur
  `action.views.map(...)`. Corrigé en ajoutant `"views": [[False, "form"]]`
  aux deux dicts (`models/appointment.py`). Les actions XML
  (`ir.actions.act_window` en `<record>`) n'étaient pas concernées : le
  serveur les complète automatiquement.
- **Confirmation directe d'un rendez-vous "re-proposé"** : le bouton
  "Confirmer" et la méthode `action_confirm()` acceptaient l'état
  `rescheduled`, mais confirmaient alors le rendez-vous avec les **anciennes**
  dates (`date_start`/`date_end`), pas la nouvelle heure proposée
  (`proposed_date_start`/`proposed_date_end`). Une fois qu'une nouvelle heure
  est proposée, seule la secrétaire peut désormais accepter ou refuser cette
  proposition ; le bouton "Confirmer" n'est plus visible/actif que depuis
  l'état "En attente".
- **Aucune contrainte n'empêchait `date_end <= date_start`** sur le
  rendez-vous lui-même (seule la date proposée par le manager était
  vérifiée). Ajout d'une contrainte Python (`@api.constrains`) et d'une
  contrainte SQL (`CHECK`) de sécurité.
- **Chevauchement de rendez-vous** : un même manager pouvait se voir
  attribuer deux rendez-vous simultanés. Une contrainte empêche maintenant
  deux rendez-vous (à l'état "En attente", "Re-proposé" ou "Confirmé") de se
  chevaucher pour le même manager.
- **Secrétaire = Manager** : un rendez-vous ne peut plus être créé avec la
  même personne comme secrétaire et comme manager (voir la section "Points
  nécessitant une décision métier" ci-dessous si ce n'est pas souhaité).
- **Champ `color` orphelin** : déclaré sur le modèle mais jamais utilisé dans
  une vue. Il est maintenant exploité pour la coloration des cartes en vue
  kanban.
- **Menu sans restriction de groupe** : le menu "Rendez-vous" est maintenant
  réservé aux utilisateurs des groupes Secrétaire/Manager du module.

### Nouvelles fonctionnalités

- **Notifications email au client** : un email est envoyé automatiquement au
  partenaire (`partner_id`, s'il a une adresse email) lorsque son rendez-vous
  est refusé, ou lorsqu'une nouvelle heure lui est proposée
  (`data/mail_template_data.xml`).
- **Champ `company_id`** (multi-société), aligné sur les autres modules du
  dépôt qui gèrent le multi-société (ex: `base_multi_company`,
  `mail_multicompany`).
- **Tests automatisés** (`tests/test_appointment.py`) couvrant : soumission
  puis confirmation, soumission puis refus, soumission puis proposition puis
  acceptation, soumission puis proposition puis refus, ainsi que les
  contrôles de sécurité et les contraintes ci-dessus.
- **Vue calendrier** : rendez-vous simultanés lisibles côte à côte, boutons
  Accepter/Refuser dans la popup (voir section "Vue calendrier" ci-dessus).

### Note : ce module n'étend pas `calendar.event`

Contrairement à ce qu'on pourrait supposer, `appointment.appointment` est un
modèle **séparé**, avec sa propre vue calendrier ; il ne fait que créer/
synchroniser un `calendar.event` en lecture seule une fois le rendez-vous
confirmé (`calendar_event_id`). C'est volontaire : modifier les vues natives
de `calendar.event` (masquer `videocall_location`/`recurrency`, etc.)
impacterait **toute** l'instance (CRM, Project, app Réunions...), pas
seulement les rendez-vous secrétariat. Ce module n'a donc pas de champ
vidéo, récurrence ou `categ_ids` à masquer/afficher : ils n'existent pas sur
`appointment.appointment`. Le champ "demandeur du rendez-vous" est déjà un
`Many2one` unique (`partner_id`, libellé "Visiteur / Client"), pas un
`partner_ids` multiple comme sur `calendar.event`.

## Points nécessitant encore une décision métier

- **Qui doit être notifié par email ?** Seul le partenaire/client
  (`partner_id`) reçoit un email pour l'instant (refus / nouvelle heure
  proposée). Faut-il aussi notifier la secrétaire par email (en plus du
  chatter/activités déjà en place) ?
- **Secrétaire = Manager** : il est désormais interdit qu'une même personne
  soit à la fois secrétaire et manager d'un même rendez-vous. Si certains
  cas d'usage (petite structure, auto-planification) doivent au contraire
  être autorisés, cette contrainte (`_check_secretary_not_manager`) devra
  être assouplie ou rendue configurable.
- **Délai limite pour proposer une nouvelle heure** : aucune limite de délai
  n'est imposée avant/après la date du rendez-vous pour proposer un
  changement d'heure. Faut-il bloquer la proposition si le rendez-vous est
  trop proche dans le temps ?
- **Suppression par un manager** : un manager peut toujours supprimer un
  rendez-vous confirmé (avec suppression en cascade de l'événement calendrier
  associé). Souhaitez-vous l'interdire également, ou exiger un motif ?
- **Couleur "Confirmé" (décision prise)** : le brief demandait `pending` =
  vert (10) tout en gardant la valeur déjà en place pour `confirmed`, qui
  était... aussi vert (10). Sur confirmation, `confirmed` a été changé pour
  "Aucune couleur" (0, neutre) afin que les 4 statuts restent distincts à
  l'écran et dans la légende. À revoir si une autre couleur neutre est
  préférée (ex: Amande = 6).
- **Couleur "Reporté"** : la palette kanban native nomme l'index 7 "Turquoise"
  (pas franchement "bleu moyen") ; l'index 8 ("Bleu") a été retenu à la place
  pour un rendu sans ambiguïté. Je n'ai pas pu vérifier le rendu réel en
  navigateur (pas d'accès UI) — à confirmer visuellement, l'index 7 reste une
  alternative facile si 8 ne convient pas.
- **Couleurs "Invitation"** : Jaune (3) pour "Nouvelle invitation" et Cyan (4)
  pour "Invitation acceptée", choisis pour rester bien distincts du vert/bleu
  des rendez-vous. Non vérifié visuellement (pas d'accès navigateur) — à
  ajuster si le rendu réel n'est pas assez tranché (alternatives : Orange=2,
  Amande=6, Framboise=9).
- **Invitation refusée : notifier les personnes représentées ?** Pour
  l'instant, seul `partner_id` (le "visiteur" d'un rendez-vous classique)
  reçoit un email de refus/reprogrammation — ce champ n'a pas de sens pour
  une invitation. Faut-il notifier les personnes de `represented_employee_ids`
  ("Représenté par") par email/activité une fois l'invitation acceptée ou
  refusée ? Rien n'est fait dans ce sens actuellement.
- **Motif de refus pour une invitation** : le même wizard que pour un
  rendez-vous est réutilisé, où le motif est **obligatoire**
  (`refusal_reason` `required=True` sur le wizard). Faut-il le rendre
  optionnel spécifiquement pour une invitation ?
- **Noms sur la carte / dans la popover** : la carte affiche pour l'instant
  un nombre ("3 personne(s)") plutôt que les noms, pour rester simple et
  fiable (récupérer les noms affichables demanderait un appel supplémentaire
  côté vue calendrier). Dans la popover, en revanche, le nouveau widget
  `MultiRecordSelector` affiche bien les **noms complets** en tags (il
  résout les display names lui-même). À harmoniser si le nombre sur la carte
  doit lui aussi devenir une liste de noms.
- **Affichage de la fonction sur le tag sélectionné** : actuellement, la
  fonction (`job_title`) n'apparaît que dans la liste déroulante de
  recherche ; une fois l'employé sélectionné, le tag n'affiche que son nom
  (`display_name`). Dites-le-moi si vous voulez aussi la fonction sur le tag
  lui-même.
- **Labels en gras dans la popover** : Odoo 17 applique déjà nativement
  `fw-bold` (Bootstrap, font-weight 700) aux libellés de champs dans le corps
  de la popover — ce n'est pas quelque chose que ce module contrôle. J'ai
  seulement repris cette même classe pour mon propre libellé "Représenté
  par", en cohérence. Je n'ai pas pu comparer au rendu réel de vos captures
  (pas d'accès navigateur) : si les labels natifs ne paraissent toujours pas
  assez gras après rafraîchissement, il faudra me préciser lesquels
  exactement pour cibler un correctif (ça pourrait être un souci de cache
  JS plutôt qu'un manque de style).
