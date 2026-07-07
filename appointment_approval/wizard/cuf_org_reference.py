# -*- coding: utf-8 -*-
"""Référentiel figé de l'organigramme officiel de la CUF et table de
correspondance entre les libellés du fichier source de personnel et cette
hiérarchie officielle. Validé avec le métier : ne pas recalculer/déduire ces
correspondances depuis le fichier Excel, les appliquer telles quelles.
"""
import unicodedata


def normalize(value):
    """Casse/accents/espaces insensibles, pour comparer des libellés informels
    à ce référentiel (ex: 'Operateur' vs 'Opérateur')."""
    if not value:
        return ""
    value = str(value).strip()
    value = unicodedata.normalize("NFKD", value)
    value = "".join(c for c in value if not unicodedata.combining(c))
    value = " ".join(value.split())
    return value.upper()


# (external_id, name, parent_external_id) -- source de vérité partagée avec
# data/hr_department_data.xml (voir scripts de génération dans l'historique).
DEPARTMENT_STRUCTURE = [
    ('dept_daf', 'Direction des Affaires Financières', None),
    ('dept_daf_saf', 'Service des Affaires Financières', 'dept_daf'),
    ('dept_daf_saf_budget', 'Bureau du Budget', 'dept_daf_saf'),
    ('dept_daf_saf_comptabilite', 'Bureau de la Comptabilité', 'dept_daf_saf'),
    ('dept_daf_impots', 'Service des Impôts', 'dept_daf'),
    ('dept_daf_impots_recensement', 'Bureau de recensement', 'dept_daf_impots'),
    ('dept_daf_impots_traitement', 'Bureau de traitement', 'dept_daf_impots'),
    ('dept_daf_impots_consultation', 'Bureau de consultation', 'dept_daf_impots'),
    ('dept_daf_regies', 'Régies Principales', 'dept_daf'),
    ('dept_daf_regies_recettes', 'Régies des recettes', 'dept_daf_regies'),
    ('dept_daf_regies_avances', "Régies d'Avances", 'dept_daf_regies'),
    ('dept_dst', 'Direction des Services Techniques', None),
    ('dept_dst_voirie', "Service de Voirie et de l'Assainissement", 'dept_dst'),
    ('dept_dst_voirie_bureau', 'Bureau de Voirie', 'dept_dst_voirie'),
    ('dept_dst_voirie_eau', "Bureau de l'Eau et de l'Assainissement", 'dept_dst_voirie'),
    ('dept_dst_voirie_parcs', 'Bureau de la gestion des parcs automobiles', 'dept_dst_voirie'),
    ('dept_dst_environnement', "Service de l'Environnement", 'dept_dst'),
    ('dept_dst_environnement_bureau', "Bureau de l'Environnement", 'dept_dst_environnement'),
    ('dept_dst_patrimoine', 'Service du Patrimoine et de la Logistique', 'dept_dst'),
    ('dept_dst_patrimoine_logistique', 'Bureau de la Logistique', 'dept_dst_patrimoine'),
    ('dept_dst_patrimoine_eclairages', 'Bureau des éclairages publics', 'dept_dst_patrimoine'),
    ('dept_dst_patrimoine_patrimoines', 'Bureau des patrimoines', 'dept_dst_patrimoine'),
    ('dept_dst_patrimoine_brigade_entretien', "Brigade d'Entretien", 'dept_dst_patrimoine'),
    ('dept_diem', 'Direction des Infrastructures et Équipements Marchands', None),
    ('dept_diem_marches', 'Service des Marchés', 'dept_diem'),
    ('dept_diem_marches_organisations', "Bureau des organisations et de l'emplacement", 'dept_diem_marches'),
    ('dept_diem_marches_recouvrement', 'Bureau de Recouvrement des droits', 'dept_diem_marches'),
    ('dept_diem_equipements', 'Service des Équipements et du Tourisme', 'dept_diem'),
    ('dept_diem_equipements_bureau', 'Bureau des Équipements', 'dept_diem_equipements'),
    ('dept_diem_equipements_abattoirs', 'Bureau des Abattoirs', 'dept_diem_equipements'),
    ('dept_diem_transports', 'Service des Transports Urbains', 'dept_diem'),
    ('dept_diem_transports_bureau', 'Bureau du transport', 'dept_diem_transports'),
    ('dept_diem_transports_gares', 'Bureau des Gares Routières', 'dept_diem_transports'),
    ('dept_ddu', 'Direction du Développement Urbain', None),
    ('dept_ddu_bdlu', 'Bureau de Développement Local Urbain (BDLU)', 'dept_ddu'),
    ('dept_ddu_urbanisme', "Service d'Urbanisme et d'Habitat", 'dept_ddu'),
    ('dept_ddu_urbanisme_bureau', "Bureau d'Urbanisme", 'dept_ddu_urbanisme'),
    ('dept_ddu_urbanisme_si', 'Bureau du système d\'Information', 'dept_ddu_urbanisme'),
    ('dept_ddu_projets', 'Service des Projets', 'dept_ddu'),
    ('dept_ddu_projets_etudes', "Bureau d'Études des Projets", 'dept_ddu_projets'),
    ('dept_ddu_projets_suivi', 'Bureau de Suivi-Évaluation des Projets', 'dept_ddu_projets'),
    ('dept_dags', 'Direction des Affaires Générales, Sociales, Sportives et Culturelles', None),
    ('dept_dags_etatcivil', "Service de l'État-Civil", 'dept_dags'),
    ('dept_dags_etatcivil_adoption', "Bureau de reconnaissance d'adoption/de rejet d'enfants naturels", 'dept_dags_etatcivil'),
    ('dept_dags_etatcivil_naissances', 'Bureau de déclaration des naissances', 'dept_dags_etatcivil'),
    ('dept_dags_bmh', "Bureau Municipal d'Hygiène (BMH)", 'dept_dags'),
    ('dept_dags_bmh_brigade', "Brigade d'Assainissement et d'Hygiène", 'dept_dags_bmh'),
    ('dept_dags_social', 'Service des Affaires Sociales', 'dept_dags'),
    ('dept_dags_social_actions', 'Bureau des Actions Sociales', 'dept_dags_social'),
    ('dept_dags_social_urgences', "Bureau d'Assistances et d'Urgences", 'dept_dags_social'),
    ('dept_dags_culture', 'Service des Affaires Culturelles, Sportives et Documentation', 'dept_dags'),
    ('dept_dags_culture_bureau', 'Bureau des Affaires Culturelles', 'dept_dags_culture'),
    ('dept_dags_culture_sports', 'Bureau des Sports et Loisirs', 'dept_dags_culture'),
    ('dept_dags_culture_archives', 'Bureau des archives et Documentation', 'dept_dags_culture'),
    ('dept_maire_conseil', 'Conseil Municipal', None),
    ('dept_maire_cabinet', 'Cabinet', None),
    ('dept_maire_prmp', 'PRMP', None),
    ('dept_maire_communication', 'Responsable de la Communication', None),
    ('dept_maire_police', 'Police Municipale', None),
    ('dept_maire_pompiers', 'Sapeurs Pompiers', None),
    ('dept_maire_gouvernance', 'Cellule de la Bonne Gouvernance et de la Lutte contre la Corruption', None),
    ('dept_maire_partenariats', 'Cellule en charge des Coopérations et des Partenariats privés', None),
    ('dept_sg_rh', 'Service de Gestion des Ressources Humaines', None),
    ('dept_sg_juridique', "Cellule d'appui juridique et contentieux", None),
    ('dept_sg_innovation', "Service d'Innovation Technologique", None),
    ('dept_sg_planification', 'Cellule de Planification et Suivi-Évaluation', None),
]

NAME_BY_XMLID = {xmlid: name for xmlid, name, _parent in DEPARTMENT_STRUCTURE}
TOP_LEVEL_XMLIDS = [xmlid for xmlid, _name, parent in DEPARTMENT_STRUCTURE if parent is None]
SERVICE_LEVEL_XMLIDS = [xmlid for xmlid, _name, parent in DEPARTMENT_STRUCTURE if parent is not None]

# Direction du fichier source -> Direction officielle (external id).
DIRECTION_RAW_TO_XMLID = {
    normalize("DIRECTION TECHNIQUES"): "dept_dst",
    normalize("DIRECTION ADMINISTRATIVE ET FINANCIERE ET DES RESSOURCES HUMAINES"): "dept_daf",
    normalize("DIRECTION DES EQUIPEMENTS ET INFRASTRUCTURES MARCHANDES"): "dept_diem",
    normalize("DIRECTION DU DEVELOPPEMENT URBAIN"): "dept_ddu",
    normalize("DIRECTION DES AFFAIRES GENERALES, SOCIALES, SPORTIVES ET CULTURELLES"): "dept_dags",
}
# Les noms officiels eux-mêmes doivent aussi être reconnus tels quels.
for _xmlid in ("dept_daf", "dept_dst", "dept_diem", "dept_ddu", "dept_dags"):
    DIRECTION_RAW_TO_XMLID[normalize(NAME_BY_XMLID[_xmlid])] = _xmlid

# Service (ou libellé assimilé) du fichier source -> département officiel le
# plus précis. Inclut les cas de changement de rattachement (RH, Police,
# Sapeurs Pompiers) : la direction indiquée dans le fichier est ignorée pour
# ces entrées, l'organigramme officiel prévaut.
SERVICE_RAW_TO_XMLID = {
    normalize("SERVICE DE VOIRIE ET DES ESPACES VERTS"): "dept_dst_voirie",
    normalize("SERVICE EAU, ASSAINISSEMENT ET ENVIRONNEMENT"): "dept_dst_environnement",
    normalize("SERVICE DU PATRIMOINE, DE LA LOGISTIQUE ET ELECTRICITE"): "dept_dst_patrimoine",
    normalize("BRIGADE D'ENTRETIEN"): "dept_dst_patrimoine_brigade_entretien",
    normalize("SERVICE DE TRANSPORTS URBAINS"): "dept_diem_transports",
    normalize("SERVICE DES MARCHES"): "dept_diem_marches",
    normalize("SERVICE TOURISME"): "dept_diem_equipements",
    normalize("BUREAU DE DEVELOPPEMENT LOCAL URBAIN"): "dept_ddu_bdlu",
    normalize("SERVICE URBANISME ET HABITAT"): "dept_ddu_urbanisme",
    normalize("SERVICE SYSTEME D'INFORMATION"): "dept_ddu_urbanisme_si",
    normalize("SERVICE DE SUIVI ET EVALUATION"): "dept_ddu_projets_suivi",
    normalize("SERVICE DU BUDGET"): "dept_daf_saf_budget",
    normalize("SERVICE COMPTABILITE"): "dept_daf_saf_comptabilite",
    normalize("SERVICE DES IMPOTS"): "dept_daf_impots",
    normalize("SERVICE DE REGIE PRINCIPALE"): "dept_daf_regies",
    normalize("SERVICE D'ETAT CIVIL"): "dept_dags_etatcivil",
    normalize("BUREAU MUNICIPAL D'HYGIENE"): "dept_dags_bmh",
    normalize("BRIGADE D'ASSAINISSEMENT ET D'HYGIENE"): "dept_dags_bmh_brigade",
    normalize("SPORTS ET LOISIRS"): "dept_dags_culture_sports",
    normalize("BUREAU DES AFFAIRES SOCIALES"): "dept_dags_social_actions",
    # Changements de rattachement (organigramme officiel prime sur le fichier) :
    normalize("SERVICE DE GESTION DES RESSOURCES HUMAINES"): "dept_sg_rh",
    normalize("POLICE MUNICIPALE"): "dept_maire_police",
    normalize("SAPEURS POMPIERS"): "dept_maire_pompiers",
}
# Les noms officiels de service/bureau eux-mêmes doivent aussi être reconnus.
for _xmlid in SERVICE_LEVEL_XMLIDS:
    SERVICE_RAW_TO_XMLID.setdefault(normalize(NAME_BY_XMLID[_xmlid]), _xmlid)
for _xmlid in TOP_LEVEL_XMLIDS:
    SERVICE_RAW_TO_XMLID.setdefault(normalize(NAME_BY_XMLID[_xmlid]), _xmlid)

# Services du fichier source sans équivalent dans l'organigramme officiel :
# ne pas créer de département, rattacher provisoirement au niveau Direction
# et signaler pour décision manuelle.
SERVICE_RAW_UNMATCHED = {
    normalize("SERVICE PENSION"),
    normalize("SECRETAIRE ADMINISTRATIF"),
    normalize("BIBLIOTHEQUE ET ARCIVES"),
    normalize("CULTURE ET COMMUNICATION"),
    normalize("SERVICE DES TRANSITS ET ABATTOIR"),
}

# Marqueur utilisé dans le fichier source quand l'employé est directement
# rattaché au niveau Direction, sans service ni bureau précis.
DIRECT_ATTACHMENT_LABEL = normalize("DIRECTION (rattachement direct)")
