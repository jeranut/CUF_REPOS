# Manuel utilisateur — Module PANNEAUX PUB CUF

Module Odoo 17 de gestion des panneaux publicitaires de la Commune Urbaine de
Fianarantsoa (CUF) : recensement des supports existants, création des devis
et factures, suivi des installations et génération de l'avis de paiement.

---

## 1. Accès au module

Menu **PANNEAUX PUB CUF** (barre de menus principale) :

```
PANNEAUX PUB CUF
└── Toutes les installations        (installation.details)
    └── Base des installations      (installation.base)
```

- **Toutes les installations** : la liste officielle des panneaux déjà
  intégrés à un devis/facture (créés via un des deux assistants décrits
  ci-dessous).
- **Base des installations** : le recensement de terrain (panneaux repérés,
  pas encore forcément facturés).

### Droits d'accès

| Modèle | Utilisateur standard | Administrateur (groupe *Réglages techniques*) |
|---|---|---|
| Base des installations | Lecture, création, modification (pas de suppression) | idem |
| Installations panneaux | Lecture, création, modification (pas de suppression) | + suppression |
| Assistants (wizards) | Lecture, création, modification (pas de suppression) | + suppression |

---

## 2. Recenser un panneau : la Base des installations

Menu **PANNEAUX PUB CUF > Toutes les installations > Base des installations**.

Chaque fiche décrit un panneau constaté sur le terrain, indépendamment de
toute vente : localisation (fokontany, quartier, secteur, proximité,
latitude/longitude), propriétaire (`prop`), nature (bois/béton/métallique),
support (poteau/façade/mur/totem/abribus/autre), dimensions, état général,
conformité, autorisation, photo, etc.

Une fiche a un statut :

- **Brouillon** : par défaut, modifiable.
- **Fait** : la fiche a été convertie en devis/installation officielle
  (voir §3). Elle n'est alors plus modifiable via le bouton **Valider**.
- **Annulé** : fiche écartée.

### Photo et vue satellite

- **Photo** : le champ *Image mWater* (`image_url`) accepte une URL
  d'image (import depuis mWater ou saisie manuelle). Seules les URL
  commençant par `http://` ou `https://` sont acceptées ; toute autre
  valeur (ou une URL invalide) affiche *« URL d'image invalide »* à la
  place de l'aperçu, par sécurité.
- **Vue satellite (Google Earth)** : générée automatiquement à partir de
  la latitude/longitude, *si* la clé API Google Maps a été configurée
  (voir §7 Réglages). Sans clé configurée, un message l'indique clairement
  à la place de la carte.

### Convertir une fiche en devis

Deux chemins sont possibles depuis la Base des installations :

**a) Depuis une fiche seule — bouton « Créer Sale Order »**

Ouvrir la fiche (statut *Brouillon*) puis cliquer sur **Créer Sale Order**.
L'assistant *Créer une installation* (`sale.base.wizard`) s'ouvre, pré-rempli
à partir de la fiche (propriétaire, dimensions, localisation,
caractéristiques). Après vérification/complément, **Valider** :

- crée (ou retrouve) le client (`res.partner`) à partir du nom du
  propriétaire,
- crée un nouveau devis (`sale.order`) et sa ligne de vente,
- crée l'installation officielle (`installation.details`),
- passe la fiche de la Base en statut **Fait**,
- ouvre le devis créé.

**b) Depuis la liste, en masse — action « Valider »**

Dans la liste **Base des installations**, sélectionner une ou plusieurs
fiches en *Brouillon*, puis utiliser l'action **Valider** (menu ⚙️ de la
liste). Contrairement au wizard ci-dessus, cette action agit sur un **devis
déjà ouvert/actif** (elle est lancée depuis le bouton **Base Panneau** d'un
devis, voir §3) : chaque fiche sélectionnée devient une ligne de ce devis et
une installation officielle, puis passe en statut **Fait**. Les champs
*Secteur*, *Fokontany* et *Quartier* sont obligatoires pour valider.

> Les deux chemins utilisent désormais la même table de correspondance
> nature/support (accents, casse et libellés variés sont normalisés de la
> même façon), pour éviter qu'un panneau soit classé différemment selon le
> chemin emprunté.

---

## 3. Créer un devis panneau depuis un devis de vente

Sur un devis (`sale.order`), deux boutons dans l'en-tête :

- **Panneau** : ouvre l'assistant *Détails d'installation - Panneau*
  (`sale.custom.wizard`) pour saisir un panneau *directement*, sans passer
  par la Base des installations (type de panneau, dimensions, localisation,
  nature/support choisis dans une liste déroulante, contenu, état,
  conformité...). **Valider** crée la ligne de vente et l'installation
  officielle liée à ce devis.
- **Base Panneau** : ouvre la liste des fiches de la Base des installations,
  filtrée sur ce devis, pour y sélectionner et **Valider** (voir §2b)
  plusieurs panneaux déjà recensés en une fois.

Un champ **Propriétaire** (`proprietaire_id`) sur le devis permet aussi de
sélectionner une fiche de la Base : le client du devis est alors
automatiquement rempli (recherché ou créé) à partir du nom du propriétaire
de cette fiche.

---

## 4. Suivi des installations officielles

Menu **Toutes les installations** liste chaque panneau facturable
(`installation.details`) : référence, propriétaire, localisation, type,
surface totale, date d'installation, statut.

Statuts :

- **Brouillon** : créée, pas encore payée.
- **Régularisé** : la facture liée a été intégralement payée (voir §5) —
  passage automatique, pas d'action manuelle nécessaire.
- **Annulé** : installation invalidée (bouton **Annuler**, réversible via
  **Repasser en brouillon**).

Chaque fiche détaille aussi les lignes de panneau (longueur/largeur/surface
de chaque support si un même dossier en regroupe plusieurs), la
localisation, le contenu affiché et l'état/conformité.

---

## 5. Facturation

Depuis le devis validé, la facture Odoo standard est utilisée. Le module
ajoute un onglet **« Quittance et Installation »** sur la facture :

- **Installation liée** : renseignée automatiquement dès que la facture est
  créée depuis le devis (aucune action requise).
- **Numéro de quittance** et **Date de quittance** : à renseigner
  **avant** d'enregistrer le paiement — un message bloquant apparaît sinon.

Quand la facture est intégralement payée (`payment_state = paid`, solde à
0), les installations liées passent automatiquement en statut
**Régularisé** et un message est posté sur la facture.

---

## 6. Avis de paiement

Sur une facture **validée** (état *Posté*), le bouton **AVIS DE PAYMENT**
génère un PDF récapitulatif à remettre au redevable :

- liste des panneaux et de leurs dimensions,
- surface totale et nombre de panneaux,
- une ligne de justification *« tarif au m² × surface totale »*, calculée à
  partir du prix réellement appliqué sur les lignes de devis des panneaux
  (hors taxes et hors autres lignes éventuelles de la facture),
- le montant total à payer en chiffres et en toutes lettres (toujours basé
  sur le montant réel de la facture, taxes comprises).

---

## 7. Réglages

**Réglages > Panneaux Pub CUF** : un seul paramètre, la **clé API Google
Maps**, utilisée pour afficher la vue satellite des installations (§2).

Alternative pour un administrateur technique : **Réglages > Technique >
Paramètres système**, paramètre `cuf.google_maps_api_key`.

Sans clé renseignée, la vue satellite affiche un message l'indiquant au
lieu de rester silencieusement vide ou en erreur.

---

## 8. Bon à savoir / limites connues

- Les statuts *Brouillon/Fait/Annulé* de la Base des installations sont
  indépendants des statuts *Brouillon/Régularisé/Annulé* des installations
  officielles : le premier suit la vie de la fiche de recensement, le
  second suit la vie du paiement de la facture.
- Une fiche de la Base passée en **Fait** ne peut plus être re-convertie
  (le bouton **Valider** bloque les fiches déjà à ce statut) ; utiliser
  directement l'installation officielle correspondante pour toute
  correction ultérieure.
- Le rapprochement automatique installation ↔ facture (§5) suppose qu'une
  facture ne mélange pas les lignes de plusieurs devis panneaux distincts
  au-delà de ce que gère la recherche par ligne de facture.
